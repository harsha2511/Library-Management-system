from flask import Flask, render_template, request, redirect, url_for, flash
from database import init_db, get_connection
import books as bk
import members as mb
import loans as ln
import reports as rp

app = Flask(__name__)
app.secret_key = "library-secret-key-2024"


def _stats():
    with get_connection() as conn:
        return {
            "total_books":   conn.execute("SELECT COUNT(*) FROM books").fetchone()[0],
            "total_copies":  conn.execute("SELECT COALESCE(SUM(total_copies),0) FROM books").fetchone()[0],
            "avail_copies":  conn.execute("SELECT COALESCE(SUM(available),0) FROM books").fetchone()[0],
            "total_members": conn.execute("SELECT COUNT(*) FROM members WHERE is_active=1").fetchone()[0],
            "active_loans":  conn.execute("SELECT COUNT(*) FROM loans WHERE returned_date IS NULL").fetchone()[0],
            "overdue":       conn.execute(
                "SELECT COUNT(*) FROM loans WHERE returned_date IS NULL AND DATE('now')>due_date"
            ).fetchone()[0],
            "total_fines":   conn.execute("SELECT COALESCE(SUM(fine),0) FROM loans").fetchone()[0],
        }


# ── Dashboard ──────────────────────────────────────────────────────────────

@app.route("/")
def dashboard():
    return render_template(
        "dashboard.html", active="dashboard",
        stats=type("S", (), _stats())(),
        top_books=rp.top_books(),
        top_members=rp.top_members(),
    )


# ── Books ──────────────────────────────────────────────────────────────────

@app.route("/books")
def books_list():
    q     = request.args.get("q", "")
    avail = request.args.get("avail", "")
    rows  = bk.search_books(q) if q else bk.list_books(available_only=bool(avail))
    return render_template("books.html", active="books", books=rows, q=q, avail=avail)


@app.route("/books/add", methods=["GET", "POST"])
def book_add():
    if request.method == "POST":
        f = request.form
        try:
            bk.add_book(f["title"], f["author"], f.get("isbn") or None,
                        f.get("genre") or None, int(f.get("copies", 1)))
            flash("Book added successfully.", "success")
            return redirect(url_for("books_list"))
        except Exception as e:
            flash(str(e), "danger")
    return render_template("book_form.html", active="add_book", book=None)


@app.route("/books/<int:bid>/edit", methods=["GET", "POST"])
def book_edit(bid):
    book = bk.get_book(bid)
    if not book:
        flash("Book not found.", "danger")
        return redirect(url_for("books_list"))
    if request.method == "POST":
        f = request.form
        try:
            bk.update_book(bid, f.get("title") or None, f.get("author") or None,
                           f.get("isbn") or None, f.get("genre") or None,
                           int(f["copies"]) if f.get("copies") else None)
            flash("Book updated.", "success")
            return redirect(url_for("books_list"))
        except Exception as e:
            flash(str(e), "danger")
    return render_template("book_form.html", active="books", book=book)


@app.route("/books/<int:bid>/delete", methods=["POST"])
def book_delete(bid):
    with get_connection() as conn:
        active = conn.execute(
            "SELECT COUNT(*) FROM loans WHERE book_id=? AND returned_date IS NULL", (bid,)
        ).fetchone()[0]
    if active:
        flash("Cannot delete — book has active loans.", "danger")
    else:
        with get_connection() as conn:
            conn.execute("DELETE FROM books WHERE id=?", (bid,))
        flash("Book deleted.", "success")
    return redirect(url_for("books_list"))


# ── Members ────────────────────────────────────────────────────────────────

@app.route("/members")
def members_list():
    q    = request.args.get("q", "")
    rows = mb.search_members(q) if q else mb.list_members()
    return render_template("members.html", active="members", members=rows, q=q)


@app.route("/members/add", methods=["GET", "POST"])
def member_add():
    if request.method == "POST":
        f = request.form
        try:
            mb.add_member(f["name"], f["email"], f.get("phone") or None)
            flash("Member registered.", "success")
            return redirect(url_for("members_list"))
        except Exception as e:
            flash(str(e), "danger")
    return render_template("member_form.html", active="add_member", member=None)


@app.route("/members/<int:mid>/edit", methods=["GET", "POST"])
def member_edit(mid):
    member = mb.get_member(mid)
    if not member:
        flash("Member not found.", "danger")
        return redirect(url_for("members_list"))
    if request.method == "POST":
        f = request.form
        try:
            mb.update_member(mid, f.get("name") or None,
                             f.get("email") or None, f.get("phone") or None)
            flash("Member updated.", "success")
            return redirect(url_for("members_list"))
        except Exception as e:
            flash(str(e), "danger")
    return render_template("member_form.html", active="members", member=member)


@app.route("/members/<int:mid>/deactivate", methods=["POST"])
def member_deactivate(mid):
    with get_connection() as conn:
        active = conn.execute(
            "SELECT COUNT(*) FROM loans WHERE member_id=? AND returned_date IS NULL", (mid,)
        ).fetchone()[0]
    if active:
        flash("Cannot deactivate — member has unreturned books.", "danger")
    else:
        with get_connection() as conn:
            conn.execute("UPDATE members SET is_active=0 WHERE id=?", (mid,))
        flash("Member deactivated.", "success")
    return redirect(url_for("members_list"))


# ── Loans ──────────────────────────────────────────────────────────────────

@app.route("/loans")
def loans_list():
    return render_template("loans.html", active="loans", loans=ln.list_active_loans())


@app.route("/loans/issue", methods=["GET", "POST"])
def loan_issue():
    if request.method == "POST":
        f = request.form
        try:
            ln.issue_book(int(f["book_id"]), int(f["member_id"]),
                          int(f.get("days", 14)))
            flash("Book issued successfully.", "success")
            return redirect(url_for("loans_list"))
        except Exception as e:
            flash(str(e), "danger")
    return render_template(
        "issue_form.html", active="issue",
        books=bk.list_books(available_only=True),
        members=mb.list_members(active_only=True),
    )


@app.route("/loans/<int:lid>/return", methods=["POST"])
def loan_return(lid):
    from datetime import date
    with get_connection() as conn:
        loan = conn.execute("SELECT * FROM loans WHERE id=?", (lid,)).fetchone()
        if loan and not loan["returned_date"]:
            from datetime import date, timedelta
            today   = date.today()
            due     = date.fromisoformat(loan["due_date"])
            overdue = max((today - due).days, 0)
            fine    = overdue * ln.FINE_PER_DAY
            conn.execute(
                "UPDATE loans SET returned_date=?, fine=? WHERE id=?",
                (today.isoformat(), fine, lid),
            )
            conn.execute(
                "UPDATE books SET available = available + 1 WHERE id=?", (loan["book_id"],)
            )
            if fine:
                flash(f"Book returned. Overdue by {overdue} day(s). Fine: Rs {fine}", "success")
            else:
                flash("Book returned on time.", "success")
    return redirect(request.referrer or url_for("loans_list"))


@app.route("/loans/overdue")
def loans_overdue():
    return render_template("overdue.html", active="overdue", loans=ln.overdue_loans())


@app.route("/loans/history")
def loans_history():
    filter_ = request.args.get("filter", "")
    fid     = request.args.get("id", "")
    mid     = int(fid) if filter_ == "member" and fid else None
    bid     = int(fid) if filter_ == "book"   and fid else None
    rows    = ln.loan_history(member_id=mid, book_id=bid)
    return render_template("history.html", active="history", loans=rows, filter=filter_, fid=fid)


# ── Reports ────────────────────────────────────────────────────────────────

@app.route("/reports")
def reports():
    return render_template(
        "reports.html", active="reports",
        s=type("S", (), _stats())(),
        top_books=rp.top_books(),
        top_members=rp.top_members(),
    )


# ── Entry ──────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5001)
