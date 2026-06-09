from database import get_connection


def summary():
    with get_connection() as conn:
        total_books   = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
        total_copies  = conn.execute("SELECT SUM(total_copies) FROM books").fetchone()[0] or 0
        avail_copies  = conn.execute("SELECT SUM(available) FROM books").fetchone()[0] or 0
        total_members = conn.execute("SELECT COUNT(*) FROM members WHERE is_active=1").fetchone()[0]
        active_loans  = conn.execute("SELECT COUNT(*) FROM loans WHERE returned_date IS NULL").fetchone()[0]
        overdue       = conn.execute(
            "SELECT COUNT(*) FROM loans WHERE returned_date IS NULL AND DATE('now') > due_date"
        ).fetchone()[0]
        total_fines   = conn.execute("SELECT SUM(fine) FROM loans").fetchone()[0] or 0

    print("\n" + "=" * 40)
    print("         LIBRARY SUMMARY REPORT")
    print("=" * 40)
    print(f"  Total book titles   : {total_books}")
    print(f"  Total copies        : {total_copies}")
    print(f"  Available copies    : {avail_copies}")
    print(f"  Active members      : {total_members}")
    print(f"  Active loans        : {active_loans}")
    print(f"  Overdue loans       : {overdue}")
    print(f"  Total fines collected: Rs {total_fines:.2f}")
    print("=" * 40)


def top_books(n=5):
    with get_connection() as conn:
        return conn.execute("""
            SELECT b.title, b.author, COUNT(l.id) AS times_borrowed
            FROM books b
            LEFT JOIN loans l ON l.book_id = b.id
            GROUP BY b.id
            ORDER BY times_borrowed DESC
            LIMIT ?
        """, (n,)).fetchall()


def top_members(n=5):
    with get_connection() as conn:
        return conn.execute("""
            SELECT m.name, m.email, COUNT(l.id) AS books_borrowed
            FROM members m
            LEFT JOIN loans l ON l.member_id = m.id
            GROUP BY m.id
            ORDER BY books_borrowed DESC
            LIMIT ?
        """, (n,)).fetchall()
