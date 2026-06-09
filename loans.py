from datetime import date, timedelta
from database import get_connection

LOAN_DAYS  = 14   # default borrow period
FINE_PER_DAY = 2  # Rs per overdue day


def issue_book(book_id, member_id, days=LOAN_DAYS):
    with get_connection() as conn:
        book = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
        if not book:
            print("  Book not found.")
            return
        if book["available"] < 1:
            print("  No copies available.")
            return
        member = conn.execute(
            "SELECT * FROM members WHERE id=? AND is_active=1", (member_id,)
        ).fetchone()
        if not member:
            print("  Member not found or inactive.")
            return
        due = date.today() + timedelta(days=days)
        conn.execute(
            "INSERT INTO loans (book_id, member_id, due_date) VALUES (?,?,?)",
            (book_id, member_id, due.isoformat()),
        )
        conn.execute("UPDATE books SET available = available - 1 WHERE id=?", (book_id,))
    print(f"  Book issued. Due date: {due}")


def return_book(loan_id):
    with get_connection() as conn:
        loan = conn.execute("SELECT * FROM loans WHERE id=?", (loan_id,)).fetchone()
        if not loan:
            print("  Loan not found.")
            return
        if loan["returned_date"]:
            print("  Book already returned.")
            return
        today     = date.today()
        due       = date.fromisoformat(loan["due_date"])
        overdue   = max((today - due).days, 0)
        fine      = overdue * FINE_PER_DAY
        conn.execute(
            "UPDATE loans SET returned_date=?, fine=? WHERE id=?",
            (today.isoformat(), fine, loan_id),
        )
        conn.execute(
            "UPDATE books SET available = available + 1 WHERE id=?", (loan["book_id"],)
        )
    if fine:
        print(f"  Book returned. Overdue by {overdue} day(s). Fine: Rs {fine}")
    else:
        print("  Book returned on time. No fine.")


def list_active_loans():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT l.id, b.title, m.name, l.issued_date, l.due_date,
                   CASE WHEN DATE('now') > l.due_date THEN 'OVERDUE' ELSE 'On time' END AS status
            FROM loans l
            JOIN books   b ON b.id = l.book_id
            JOIN members m ON m.id = l.member_id
            WHERE l.returned_date IS NULL
            ORDER BY l.due_date
        """).fetchall()
    return rows


def loan_history(member_id=None, book_id=None):
    with get_connection() as conn:
        query = """
            SELECT l.id, b.title, m.name, l.issued_date, l.due_date,
                   l.returned_date, l.fine
            FROM loans l
            JOIN books   b ON b.id = l.book_id
            JOIN members m ON m.id = l.member_id
            WHERE 1=1
        """
        params = []
        if member_id:
            query += " AND l.member_id=?"
            params.append(member_id)
        if book_id:
            query += " AND l.book_id=?"
            params.append(book_id)
        query += " ORDER BY l.issued_date DESC"
        return conn.execute(query, params).fetchall()


def overdue_loans():
    with get_connection() as conn:
        return conn.execute("""
            SELECT l.id, b.title, m.name, m.email, l.due_date,
                   (JULIANDAY('now') - JULIANDAY(l.due_date)) AS days_overdue,
                   (JULIANDAY('now') - JULIANDAY(l.due_date)) * ? AS estimated_fine
            FROM loans l
            JOIN books   b ON b.id = l.book_id
            JOIN members m ON m.id = l.member_id
            WHERE l.returned_date IS NULL AND DATE('now') > l.due_date
            ORDER BY days_overdue DESC
        """, (FINE_PER_DAY,)).fetchall()
