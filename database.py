import sqlite3
from contextlib import contextmanager

DB_PATH = "library.db"


@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with get_connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS members (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT    NOT NULL,
                email       TEXT    NOT NULL UNIQUE,
                phone       TEXT,
                joined_date TEXT    NOT NULL DEFAULT (DATE('now')),
                is_active   INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS books (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                title         TEXT    NOT NULL,
                author        TEXT    NOT NULL,
                isbn          TEXT    UNIQUE,
                genre         TEXT,
                total_copies  INTEGER NOT NULL DEFAULT 1,
                available     INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS loans (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id      INTEGER NOT NULL REFERENCES books(id),
                member_id    INTEGER NOT NULL REFERENCES members(id),
                issued_date  TEXT    NOT NULL DEFAULT (DATE('now')),
                due_date     TEXT    NOT NULL,
                returned_date TEXT,
                fine         REAL    NOT NULL DEFAULT 0
            );
        """)
