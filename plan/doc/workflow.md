# Project Workflow Documentation

Complete file-by-file workflow for the Library Management System.

---

## Architecture Overview

```
User (Browser / Terminal)
        │
        ├──► app.py  (Flask Web UI — port 5001)
        │         │
        └──► main.py (Terminal CLI)
                  │
        ┌─────────┼──────────────┐
        ▼         ▼              ▼
     books.py  members.py    loans.py
        │         │              │
        └─────────┴──────────────┘
                  │
             database.py
                  │
             library.db  (SQLite)
                  │
             reports.py (read-only queries)
```

---

## File Workflows

---

### `database.py`

**Role:** Foundation layer — database initialisation and connection management.

**Workflow:**

```
Application starts
       │
       ▼
init_db() called
       │
       ▼
Opens library.db (creates it if missing)
       │
       ▼
Executes CREATE TABLE IF NOT EXISTS for:
   • members  (id, name, email, phone, joined_date, is_active)
   • books    (id, title, author, isbn, genre, total_copies, available)
   • loans    (id, book_id, member_id, issued_date, due_date, returned_date, fine)
       │
       ▼
PRAGMA foreign_keys = ON  (enforces referential integrity)
       │
       ▼
Returns — DB is ready for use

─────────────────────────────────────
get_connection()  [context manager]
─────────────────────────────────────
called by any module that needs the DB
       │
       ▼
Opens sqlite3 connection
Sets row_factory = sqlite3.Row  (enables column-name access)
       │
       ▼
Yields connection to caller
       │
       ├── SUCCESS → conn.commit()
       └── EXCEPTION → conn.rollback() → re-raise
       │
       ▼
conn.close()  (always, via finally)
```

**Consumed by:** `books.py`, `members.py`, `loans.py`, `reports.py`, `app.py`

---

### `books.py`

**Role:** All CRUD operations for the `books` table.

**Workflow:**

```
add_book(title, author, isbn, genre, copies)
       │
       ▼
INSERT INTO books  (available = total_copies on creation)
       │
       ▼
Print confirmation

─────────────────────────────────

list_books(available_only=False)
       │
       ▼
SELECT * FROM books
  WHERE available > 0   ← if available_only=True
ORDER BY title
       │
       ▼
Returns list of Row objects

─────────────────────────────────

search_books(keyword)
       │
       ▼
SELECT * FROM books
  WHERE title LIKE %kw% OR author LIKE %kw% OR genre LIKE %kw%
       │
       ▼
Returns matching rows

─────────────────────────────────

update_book(book_id, ...)
       │
       ▼
Fetch current book  →  merge new values over existing
If copies changed  →  adjust available = available + (new - old)
       │
       ▼
UPDATE books SET ... WHERE id=?

─────────────────────────────────

delete_book(book_id)
       │
       ▼
Check active loans:
  SELECT COUNT(*) FROM loans WHERE book_id=? AND returned_date IS NULL
       │
       ├── active loans exist → abort with message
       └── no active loans   → DELETE FROM books WHERE id=?
```

**Depends on:** `database.py`  
**Used by:** `main.py`, `app.py`

---

### `members.py`

**Role:** All CRUD operations for the `members` table.

**Workflow:**

```
add_member(name, email, phone)
       │
       ▼
INSERT INTO members  (joined_date defaults to today, is_active=1)

─────────────────────────────────

list_members(active_only=False)
       │
       ▼
SELECT * FROM members
  WHERE is_active=1   ← if active_only=True
ORDER BY name

─────────────────────────────────

search_members(keyword)
       │
       ▼
SELECT * FROM members
  WHERE name LIKE %kw% OR email LIKE %kw%

─────────────────────────────────

update_member(member_id, name, email, phone)
       │
       ▼
Fetch current member  →  merge new values
UPDATE members SET name=?, email=?, phone=? WHERE id=?

─────────────────────────────────

deactivate_member(member_id)
       │
       ▼
Check unreturned books:
  SELECT COUNT(*) FROM loans
    WHERE member_id=? AND returned_date IS NULL
       │
       ├── books outstanding → abort with message
       └── all returned      → UPDATE members SET is_active=0 WHERE id=?
```

**Depends on:** `database.py`  
**Used by:** `main.py`, `app.py`

---

### `loans.py`

**Role:** Core business logic — issuing books, returning books, fine calculation.

**Constants:**
- `LOAN_DAYS = 14` — default borrow period
- `FINE_PER_DAY = 2` — Rs per overdue day

**Workflow:**

```
issue_book(book_id, member_id, days=14)
       │
       ▼
Validate book exists AND available > 0
Validate member exists AND is_active = 1
       │
       ▼
due_date = today + days
INSERT INTO loans (book_id, member_id, due_date)
UPDATE books SET available = available - 1 WHERE id=book_id
       │
       ▼
Print due date

─────────────────────────────────

return_book(loan_id)
       │
       ▼
Fetch loan  →  check not already returned
       │
       ▼
overdue_days = max(today - due_date, 0)
fine         = overdue_days × FINE_PER_DAY
       │
       ▼
UPDATE loans SET returned_date=today, fine=fine WHERE id=?
UPDATE books  SET available = available + 1 WHERE id=book_id
       │
       ▼
Print fine (if any)

─────────────────────────────────

list_active_loans()
       │
       ▼
SELECT loans JOIN books JOIN members
  WHERE returned_date IS NULL
  + computed status: 'OVERDUE' if DATE('now') > due_date

─────────────────────────────────

overdue_loans()
       │
       ▼
SELECT loans JOIN books JOIN members
  WHERE returned_date IS NULL AND DATE('now') > due_date
  + days_overdue = JULIANDAY('now') - JULIANDAY(due_date)
  + estimated_fine = days_overdue × FINE_PER_DAY

─────────────────────────────────

loan_history(member_id=None, book_id=None)
       │
       ▼
SELECT all loans JOIN books JOIN members
  WHERE member_id=? (optional)  AND book_id=? (optional)
ORDER BY issued_date DESC
```

**Depends on:** `database.py`  
**Used by:** `main.py`, `app.py`

---

### `reports.py`

**Role:** Read-only aggregate queries for statistics and rankings.

**Workflow:**

```
summary()
       │
       ▼
Runs 7 COUNT / SUM queries across books, members, loans
Prints formatted summary table to stdout

─────────────────────────────────

top_books(n=5)
       │
       ▼
SELECT books LEFT JOIN loans
  GROUP BY book_id
  ORDER BY COUNT(loans.id) DESC
  LIMIT n
Returns: title, author, times_borrowed

─────────────────────────────────

top_members(n=5)
       │
       ▼
SELECT members LEFT JOIN loans
  GROUP BY member_id
  ORDER BY COUNT(loans.id) DESC
  LIMIT n
Returns: name, email, books_borrowed
```

**Depends on:** `database.py`  
**Used by:** `main.py`, `app.py`

---

### `main.py`

**Role:** Terminal CLI — interactive menu-driven interface.

**Workflow:**

```
python main.py
       │
       ▼
init_db()  ← ensures DB + schema exist
       │
       ▼
Main Menu loop:
  ├── 1 → books_menu()
  │         ├── 1 Add book     → bk.add_book()
  │         ├── 2 List all     → bk.list_books()
  │         ├── 3 Available    → bk.list_books(available_only=True)
  │         ├── 4 Search       → bk.search_books()
  │         ├── 5 Update       → bk.update_book()
  │         └── 6 Delete       → bk.delete_book()
  │
  ├── 2 → members_menu()
  │         ├── 1 Register     → mb.add_member()
  │         ├── 2 List all     → mb.list_members()
  │         ├── 3 Search       → mb.search_members()
  │         ├── 4 Update       → mb.update_member()
  │         └── 5 Deactivate   → mb.deactivate_member()
  │
  ├── 3 → loans_menu()
  │         ├── 1 Issue book   → ln.issue_book()
  │         ├── 2 Return book  → ln.return_book()
  │         ├── 3 Active loans → ln.list_active_loans()
  │         ├── 4 Overdue      → ln.overdue_loans()
  │         ├── 5 History/member → ln.loan_history(member_id)
  │         └── 6 History/book   → ln.loan_history(book_id)
  │
  ├── 4 → reports_menu()
  │         ├── 1 Summary      → rp.summary()
  │         ├── 2 Top books    → rp.top_books()
  │         └── 3 Top members  → rp.top_members()
  │
  └── 0 → Exit
```

**Depends on:** `database.py`, `books.py`, `members.py`, `loans.py`, `reports.py`

---

### `app.py`

**Role:** Flask web server — HTTP routes mapped to the same business logic used by the CLI.

**Startup Workflow:**

```
python app.py
       │
       ▼
init_db()  ← ensures DB + schema exist
       │
       ▼
Flask dev server starts on port 5001
       │
       ▼
Waits for HTTP requests
```

**Request Lifecycle:**

```
Browser sends HTTP request
       │
       ▼
Flask router matches URL to view function
       │
       ▼
View function calls business module (books/members/loans/reports)
       │
       ▼
Business module calls database.py → queries SQLite
       │
       ▼
View function passes data to Jinja2 template
       │
       ▼
Template renders HTML → sent back to browser
```

**Route Map:**

```
GET  /                      → dashboard()      → dashboard.html
GET  /books                 → books_list()     → books.html
GET  /books/add             → book_add()       → book_form.html
POST /books/add             → book_add()       → redirect /books
GET  /books/<id>/edit       → book_edit()      → book_form.html
POST /books/<id>/edit       → book_edit()      → redirect /books
POST /books/<id>/delete     → book_delete()    → redirect /books
GET  /members               → members_list()   → members.html
GET  /members/add           → member_add()     → member_form.html
POST /members/add           → member_add()     → redirect /members
GET  /members/<id>/edit     → member_edit()    → member_form.html
POST /members/<id>/edit     → member_edit()    → redirect /members
POST /members/<id>/deactivate → member_deactivate() → redirect /members
GET  /loans                 → loans_list()     → loans.html
GET  /loans/issue           → loan_issue()     → issue_form.html
POST /loans/issue           → loan_issue()     → redirect /loans
POST /loans/<id>/return     → loan_return()    → redirect back
GET  /loans/overdue         → loans_overdue()  → overdue.html
GET  /loans/history         → loans_history()  → history.html
GET  /reports               → reports()        → reports.html
```

**Depends on:** `database.py`, `books.py`, `members.py`, `loans.py`, `reports.py`  
**Renders:** all files in `templates/`

---

## Templates Workflow

All templates extend `base.html` using Jinja2 template inheritance.

```
base.html
  │  Provides: sidebar nav, Bootstrap CSS/JS, flash message display
  │
  ├── dashboard.html   → stat cards + top books/members tables
  ├── books.html       → filterable book table + edit/delete actions
  ├── book_form.html   → add/edit form (shared via book variable)
  ├── members.html     → searchable member table + deactivate action
  ├── member_form.html → add/edit form (shared via member variable)
  ├── loans.html       → active loans table + return button
  ├── issue_form.html  → dropdowns for book + member + duration input
  ├── overdue.html     → overdue loans with days + fine columns
  ├── history.html     → full history with member/book filter
  └── reports.html     → summary stats + top-5 tables
```

**Data flow into templates:**

```
app.py view function
       │  passes variables via render_template("template.html", key=value)
       ▼
Jinja2 renders {{ variable }} and {% for %} / {% if %} blocks
       │
       ▼
Final HTML sent to browser
```

---

## End-to-End Flow Examples

### Issuing a Book

```
User fills /loans/issue form
       │
       ▼
POST /loans/issue  →  app.py:loan_issue()
       │
       ▼
loans.py:issue_book(book_id, member_id, days)
       │
       ├── SELECT book  → check available > 0
       ├── SELECT member → check is_active = 1
       ├── INSERT INTO loans (due_date = today + days)
       └── UPDATE books SET available = available - 1
       │
       ▼
Flash "Book issued successfully."
Redirect → /loans
```

### Returning a Book with Fine

```
User clicks Return on /loans or /loans/overdue
       │
       ▼
POST /loans/<id>/return  →  app.py:loan_return()
       │
       ▼
SELECT loan by id
overdue_days = max(today - due_date, 0)
fine = overdue_days × Rs 2
       │
       ▼
UPDATE loans SET returned_date=today, fine=fine
UPDATE books SET available = available + 1
       │
       ▼
Flash message with fine amount (if any)
Redirect back to previous page
```

---

## Data Integrity Rules

| Rule | Enforced by |
|------|-------------|
| Foreign keys (loans → books/members) | SQLite PRAGMA foreign_keys = ON |
| Unique email per member | UNIQUE constraint on members.email |
| Unique ISBN per book | UNIQUE constraint on books.isbn |
| Cannot delete book with active loans | Application-level check in app.py / books.py |
| Cannot deactivate member with active loans | Application-level check in app.py / members.py |
| available never goes negative | Checked before INSERT in loans.py:issue_book() |
| All writes atomic | `get_connection()` wraps in transaction with rollback |
