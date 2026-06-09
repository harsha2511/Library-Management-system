# Library Management System

A full-featured Library Management System built with **Python**, **SQLite**, and **Flask**.  
Supports two interfaces: a terminal CLI and a browser-based web UI.

---

## Features

| Module | Capabilities |
|--------|-------------|
| Books | Add, list, search, update, delete books with copy tracking |
| Members | Register, search, update, deactivate members |
| Loans | Issue books, return with automatic fine calculation, overdue tracking |
| Reports | Dashboard stats, top borrowed books, top active members |

---

## Project Structure

```
Library Management System/
│
├── app.py            → Flask web application (port 5001)
├── main.py           → Terminal CLI application
├── database.py       → SQLite setup, schema creation, connection manager
├── books.py          → Book CRUD logic
├── members.py        → Member CRUD logic
├── loans.py          → Loan issue / return / overdue logic
├── reports.py        → Reporting and summary queries
│
├── templates/        → Jinja2 HTML templates (Flask UI)
│   ├── base.html
│   ├── dashboard.html
│   ├── books.html
│   ├── book_form.html
│   ├── members.html
│   ├── member_form.html
│   ├── loans.html
│   ├── issue_form.html
│   ├── overdue.html
│   ├── history.html
│   └── reports.html
│
├── plan/
│   └── doc/          → Workflow documentation for every file
│
├── library.db        → SQLite database (auto-created on first run)
└── venv/             → Python virtual environment
```

---

## Database Schema

```sql
-- Members table
CREATE TABLE members (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL,
    email       TEXT    NOT NULL UNIQUE,
    phone       TEXT,
    joined_date TEXT    NOT NULL DEFAULT (DATE('now')),
    is_active   INTEGER NOT NULL DEFAULT 1
);

-- Books table
CREATE TABLE books (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    title         TEXT    NOT NULL,
    author        TEXT    NOT NULL,
    isbn          TEXT    UNIQUE,
    genre         TEXT,
    total_copies  INTEGER NOT NULL DEFAULT 1,
    available     INTEGER NOT NULL DEFAULT 1
);

-- Loans table
CREATE TABLE loans (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id       INTEGER NOT NULL REFERENCES books(id),
    member_id     INTEGER NOT NULL REFERENCES members(id),
    issued_date   TEXT    NOT NULL DEFAULT (DATE('now')),
    due_date      TEXT    NOT NULL,
    returned_date TEXT,
    fine          REAL    NOT NULL DEFAULT 0
);
```

---

## Setup & Run

### Prerequisites
- Python 3.8+

### 1. Clone / navigate to the project
```bash
cd "Library Management System"
```

### 2. Create and activate virtual environment
```bash
python3 -m venv venv
source venv/bin/activate        # macOS / Linux
venv\Scripts\activate           # Windows
```

### 3. Install dependencies
```bash
pip install flask
```

### 4. Run the Web App (recommended)
```bash
python app.py
```
Open **http://localhost:5001** in your browser.

### 5. Run the CLI (alternative)
```bash
python main.py
```

---

## Web App Pages

| Route | Page |
|-------|------|
| `/` | Dashboard — stats + top books/members |
| `/books` | Browse, search, filter books |
| `/books/add` | Add a new book |
| `/books/<id>/edit` | Edit book details |
| `/members` | Browse, search members |
| `/members/add` | Register a new member |
| `/loans` | All active loans |
| `/loans/issue` | Issue a book to a member |
| `/loans/overdue` | Overdue loans with fine estimate |
| `/loans/history` | Full loan history (filter by member/book) |
| `/reports` | Summary stats and top-5 tables |

---

## Business Rules

- Default loan period: **14 days**
- Overdue fine: **Rs 2 per day**
- A book cannot be deleted while it has active (unreturned) loans
- A member cannot be deactivated while they hold unreturned books
- Foreign keys are enforced at the SQLite level
- All writes are wrapped in transactions with automatic rollback on error

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Language | Python 3 |
| Database | SQLite 3 (via `sqlite3` stdlib) |
| Web Framework | Flask 3.x |
| UI Styling | Bootstrap 5.3 + Bootstrap Icons |
| Templating | Jinja2 |
| CLI Interface | Python `input()` loop |
