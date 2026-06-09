from database import get_connection


def add_book(title, author, isbn=None, genre=None, copies=1):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO books (title, author, isbn, genre, total_copies, available) VALUES (?,?,?,?,?,?)",
            (title, author, isbn, genre, copies, copies),
        )
    print(f"  Book '{title}' added successfully.")


def list_books(available_only=False):
    with get_connection() as conn:
        if available_only:
            rows = conn.execute(
                "SELECT * FROM books WHERE available > 0 ORDER BY title"
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM books ORDER BY title").fetchall()
    return rows


def search_books(keyword):
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM books WHERE title LIKE ? OR author LIKE ? OR genre LIKE ?",
            (f"%{keyword}%", f"%{keyword}%", f"%{keyword}%"),
        ).fetchall()
    return rows


def get_book(book_id):
    with get_connection() as conn:
        return conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()


def update_book(book_id, title=None, author=None, isbn=None, genre=None, copies=None):
    book = get_book(book_id)
    if not book:
        print("  Book not found.")
        return
    title   = title   or book["title"]
    author  = author  or book["author"]
    isbn    = isbn    or book["isbn"]
    genre   = genre   or book["genre"]
    if copies is not None:
        diff = copies - book["total_copies"]
        new_available = book["available"] + diff
    else:
        copies        = book["total_copies"]
        new_available = book["available"]
    with get_connection() as conn:
        conn.execute(
            "UPDATE books SET title=?, author=?, isbn=?, genre=?, total_copies=?, available=? WHERE id=?",
            (title, author, isbn, genre, copies, new_available, book_id),
        )
    print("  Book updated.")


def delete_book(book_id):
    with get_connection() as conn:
        active = conn.execute(
            "SELECT COUNT(*) FROM loans WHERE book_id=? AND returned_date IS NULL", (book_id,)
        ).fetchone()[0]
        if active:
            print("  Cannot delete — book has active loans.")
            return
        conn.execute("DELETE FROM books WHERE id=?", (book_id,))
    print("  Book deleted.")
