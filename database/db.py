"""
database/db.py — SQLite data layer for Spendly.

No ORM: raw sqlite3 only, per project convention (see CLAUDE.md).
"""

import sqlite3
from datetime import date
from pathlib import Path

from werkzeug.security import generate_password_hash

# db.py lives in database/, so the project root is its parent directory.
# Resolved via __file__ (not cwd) so the db file always lands in the
# project root regardless of where the process is launched from.
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "expense_tracker.db"

CATEGORIES = [
    "Food", "Transport", "Bills", "Health",
    "Entertainment", "Shopping", "Other",
]


def get_db():
    """Open a new SQLite connection with dict-like rows and FK enforcement."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create tables if they don't already exist. Safe to call repeatedly."""
    conn = get_db()
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now'))
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                date TEXT NOT NULL,
                description TEXT,
                created_at TEXT DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        """)
        conn.commit()
    finally:
        conn.close()


def seed_db():
    """Insert demo user + sample expenses, but only on an empty database."""
    conn = get_db()
    try:
        existing = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()
        if existing["c"] > 0:
            return  # already seeded — idempotent no-op

        password_hash = generate_password_hash("demo123")
        cursor = conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            ("Demo User", "demo@spendly.com", password_hash),
        )
        user_id = cursor.lastrowid

        today = date.today()
        year, month = today.year, today.month

        def d(day):
            return f"{year:04d}-{month:02d}-{day:02d}"

        sample_expenses = [
            (user_id, 45.50, "Food",          d(2),  "Groceries at Trader Joe's"),
            (user_id, 12.00, "Transport",     d(3),  "Metro card top-up"),
            (user_id, 89.99, "Bills",         d(5),  "Internet bill"),
            (user_id, 25.00, "Health",        d(8),  "Pharmacy — vitamins"),
            (user_id, 15.75, "Entertainment", d(11), "Movie tickets"),
            (user_id, 60.20, "Shopping",      d(14), "New t-shirts"),
            (user_id, 9.50,  "Other",         d(17), "Parking meter"),
            (user_id, 32.40, "Food",          d(20), "Dinner with friends"),
        ]

        conn.executemany(
            """
            INSERT INTO expenses (user_id, amount, category, date, description)
            VALUES (?, ?, ?, ?, ?)
            """,
            sample_expenses,
        )
        conn.commit()
    finally:
        conn.close()
