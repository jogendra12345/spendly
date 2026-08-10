"""
Tests for Step 01 — Database Setup (database/db.py).

These tests are written purely from the spec at
`.claude/specs/01-database-setup.md`. They do not assume anything about
db.py's internals beyond the documented public API:
    - get_db() -> sqlite3.Connection
    - init_db() -> None
    - seed_db() -> None
    - CATEGORIES -> list[str]
    - DB_PATH -> module-level path used by get_db()/init_db()

Isolation strategy: each test monkeypatches `database.db.DB_PATH` to point
at a fresh file inside pytest's per-test `tmp_path`, so tests never touch
the real spendly.db and never share state with each other.
"""

import re
import sqlite3

import pytest
from werkzeug.security import check_password_hash

from database import db as db_module
from database.db import CATEGORIES, get_db, init_db, seed_db

EXPECTED_CATEGORIES = [
    "Food",
    "Transport",
    "Bills",
    "Health",
    "Entertainment",
    "Shopping",
    "Other",
]

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# The original spec called for 8 sample expenses; seed_db() was later
# deliberately expanded to 20 (one per category, repeated) to give the
# profile page's transaction table/category breakdown richer demo data.
EXPECTED_EXPENSE_COUNT = 20


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def temp_db_path(tmp_path, monkeypatch):
    """Point database.db.DB_PATH at an isolated, throwaway file."""
    db_path = tmp_path / "test_spendly.db"
    monkeypatch.setattr(db_module, "DB_PATH", db_path)
    return db_path


@pytest.fixture
def initialized_db(temp_db_path):
    """A temp DB with schema created (tables exist, no data)."""
    init_db()
    return temp_db_path


@pytest.fixture
def seeded_db(initialized_db):
    """A temp DB with schema created and demo data seeded."""
    seed_db()
    return initialized_db


def _table_names(conn):
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table'"
    ).fetchall()
    return {row["name"] for row in rows}


def _columns(conn, table):
    """Return dict of column_name -> PRAGMA table_info row (as sqlite3.Row)."""
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return {row["name"]: row for row in rows}


# ---------------------------------------------------------------------------
# CATEGORIES constant
# ---------------------------------------------------------------------------

class TestCategories:
    def test_categories_match_fixed_list(self):
        assert list(CATEGORIES) == EXPECTED_CATEGORIES, (
            "CATEGORIES must exactly match the fixed list from the spec: "
            f"{EXPECTED_CATEGORIES}"
        )


# ---------------------------------------------------------------------------
# init_db()
# ---------------------------------------------------------------------------

class TestInitDb:
    def test_creates_database_file(self, temp_db_path):
        assert not temp_db_path.exists(), "Precondition: file should not exist yet"
        init_db()
        assert temp_db_path.exists(), "init_db() should create the database file on disk"

    def test_creates_users_and_expenses_tables(self, initialized_db):
        conn = get_db()
        try:
            tables = _table_names(conn)
            assert "users" in tables, "users table must be created"
            assert "expenses" in tables, "expenses table must be created"
        finally:
            conn.close()

    def test_is_idempotent_safe_to_call_multiple_times(self, temp_db_path):
        # Should not raise on repeated calls, and schema should remain intact.
        init_db()
        init_db()
        init_db()

        conn = get_db()
        try:
            tables = _table_names(conn)
            assert "users" in tables
            assert "expenses" in tables
        finally:
            conn.close()

    def test_users_table_schema(self, initialized_db):
        conn = get_db()
        try:
            cols = _columns(conn, "users")
            for expected_col in ("id", "name", "email", "password_hash", "created_at"):
                assert expected_col in cols, f"users table missing column '{expected_col}'"

            assert cols["id"]["pk"] == 1, "users.id must be the primary key"
            assert cols["name"]["notnull"] == 1, "users.name must be NOT NULL"
            assert cols["email"]["notnull"] == 1, "users.email must be NOT NULL"
            assert cols["password_hash"]["notnull"] == 1, (
                "users.password_hash must be NOT NULL"
            )
        finally:
            conn.close()

    def test_expenses_table_schema(self, initialized_db):
        conn = get_db()
        try:
            cols = _columns(conn, "expenses")
            for expected_col in (
                "id",
                "user_id",
                "amount",
                "category",
                "date",
                "description",
                "created_at",
            ):
                assert expected_col in cols, f"expenses table missing column '{expected_col}'"

            assert cols["id"]["pk"] == 1, "expenses.id must be the primary key"
            assert cols["user_id"]["notnull"] == 1, "expenses.user_id must be NOT NULL"
            assert cols["amount"]["notnull"] == 1, "expenses.amount must be NOT NULL"
            assert cols["category"]["notnull"] == 1, "expenses.category must be NOT NULL"
            assert cols["date"]["notnull"] == 1, "expenses.date must be NOT NULL"
            assert cols["description"]["notnull"] == 0, (
                "expenses.description must be nullable"
            )
        finally:
            conn.close()

    def test_expenses_has_foreign_key_to_users(self, initialized_db):
        conn = get_db()
        try:
            fk_rows = conn.execute("PRAGMA foreign_key_list(expenses)").fetchall()
            assert len(fk_rows) >= 1, "expenses table must declare a foreign key"
            fk = fk_rows[0]
            assert fk["table"] == "users", "expenses foreign key must reference users table"
            assert fk["from"] == "user_id", "expenses foreign key column must be user_id"
        finally:
            conn.close()


# ---------------------------------------------------------------------------
# get_db()
# ---------------------------------------------------------------------------

class TestGetDb:
    def test_returns_connection_with_row_factory(self, initialized_db):
        conn = get_db()
        try:
            assert conn.row_factory is sqlite3.Row, (
                "get_db() must set row_factory = sqlite3.Row for dict-like row access"
            )
        finally:
            conn.close()

    def test_row_supports_dict_like_access(self, initialized_db):
        conn = get_db()
        try:
            conn.execute(
                "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                ("Alice", "alice@example.com", "hashed-value"),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM users WHERE email = ?", ("alice@example.com",)
            ).fetchone()
            assert row["name"] == "Alice", "Row should support dict-style column access by name"
            assert row["email"] == "alice@example.com"
        finally:
            conn.close()

    def test_foreign_keys_pragma_enabled(self, initialized_db):
        conn = get_db()
        try:
            fk_status = conn.execute("PRAGMA foreign_keys").fetchone()[0]
            assert fk_status == 1, (
                "get_db() must enable PRAGMA foreign_keys = ON for every connection"
            )
        finally:
            conn.close()


# ---------------------------------------------------------------------------
# seed_db()
# ---------------------------------------------------------------------------

class TestSeedDb:
    def test_creates_demo_user(self, seeded_db):
        conn = get_db()
        try:
            user = conn.execute(
                "SELECT * FROM users WHERE email = ?", ("demo@spendly.com",)
            ).fetchone()
            assert user is not None, "seed_db() must create the demo user"
            assert user["name"] == "Demo User"
            assert user["email"] == "demo@spendly.com"
        finally:
            conn.close()

    def test_demo_password_is_hashed_not_plaintext(self, seeded_db):
        conn = get_db()
        try:
            user = conn.execute(
                "SELECT * FROM users WHERE email = ?", ("demo@spendly.com",)
            ).fetchone()
            assert user["password_hash"] != "demo123", (
                "Password must be hashed, not stored in plaintext"
            )
            assert check_password_hash(user["password_hash"], "demo123"), (
                "Stored hash must validate against the known demo password 'demo123'"
            )
        finally:
            conn.close()

    def test_creates_sample_expenses(self, seeded_db):
        conn = get_db()
        try:
            count = conn.execute("SELECT COUNT(*) AS c FROM expenses").fetchone()["c"]
            assert count == EXPECTED_EXPENSE_COUNT, (
                f"seed_db() must insert exactly {EXPECTED_EXPENSE_COUNT} sample expenses, got {count}"
            )
        finally:
            conn.close()

    def test_all_sample_expenses_linked_to_demo_user(self, seeded_db):
        conn = get_db()
        try:
            demo_user = conn.execute(
                "SELECT id FROM users WHERE email = ?", ("demo@spendly.com",)
            ).fetchone()
            expenses = conn.execute("SELECT * FROM expenses").fetchall()
            assert len(expenses) > 0
            for expense in expenses:
                assert expense["user_id"] == demo_user["id"], (
                    "All sample expenses must belong to the demo user"
                )
        finally:
            conn.close()

    def test_expenses_cover_every_category(self, seeded_db):
        conn = get_db()
        try:
            rows = conn.execute("SELECT DISTINCT category FROM expenses").fetchall()
            seeded_categories = {row["category"] for row in rows}
            missing = set(EXPECTED_CATEGORIES) - seeded_categories
            assert not missing, (
                f"seed_db() must include at least one expense per category; "
                f"missing categories: {missing}"
            )
        finally:
            conn.close()

    def test_expense_categories_are_valid(self, seeded_db):
        conn = get_db()
        try:
            rows = conn.execute("SELECT category FROM expenses").fetchall()
            for row in rows:
                assert row["category"] in EXPECTED_CATEGORIES, (
                    f"Unexpected category '{row['category']}' not in fixed category list"
                )
        finally:
            conn.close()

    def test_expense_dates_are_yyyy_mm_dd(self, seeded_db):
        conn = get_db()
        try:
            rows = conn.execute("SELECT date FROM expenses").fetchall()
            for row in rows:
                assert DATE_RE.match(row["date"]), (
                    f"Expense date '{row['date']}' is not in YYYY-MM-DD format"
                )
        finally:
            conn.close()

    def test_expense_amount_is_real_not_integer(self, seeded_db):
        conn = get_db()
        try:
            rows = conn.execute("SELECT amount FROM expenses").fetchall()
            assert len(rows) > 0
            for row in rows:
                assert isinstance(row["amount"], float), (
                    "expenses.amount must be stored as REAL (float), not INTEGER"
                )
        finally:
            conn.close()

    def test_does_not_duplicate_demo_user_on_repeated_calls(self, seeded_db):
        # seeded_db fixture already called seed_db() once via init_db chain.
        seed_db()
        seed_db()

        conn = get_db()
        try:
            count = conn.execute(
                "SELECT COUNT(*) AS c FROM users WHERE email = ?",
                ("demo@spendly.com",),
            ).fetchone()["c"]
            assert count == 1, "seed_db() must not create duplicate demo users on repeated calls"
        finally:
            conn.close()

    def test_does_not_duplicate_expenses_on_repeated_calls(self, seeded_db):
        seed_db()
        seed_db()

        conn = get_db()
        try:
            count = conn.execute("SELECT COUNT(*) AS c FROM expenses").fetchone()["c"]
            assert count == EXPECTED_EXPENSE_COUNT, (
                "seed_db() must not duplicate sample expenses on repeated calls"
            )
        finally:
            conn.close()


# ---------------------------------------------------------------------------
# Constraint enforcement
# ---------------------------------------------------------------------------

class TestConstraints:
    def test_duplicate_email_raises_integrity_error(self, initialized_db):
        conn = get_db()
        try:
            conn.execute(
                "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                ("Bob", "bob@example.com", "hash1"),
            )
            conn.commit()

            with pytest.raises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                    ("Bob Two", "bob@example.com", "hash2"),
                )
                conn.commit()
        finally:
            conn.close()

    def test_expense_with_nonexistent_user_id_raises_integrity_error(self, initialized_db):
        conn = get_db()
        try:
            # Sanity check: foreign keys must be enforced on this connection.
            fk_status = conn.execute("PRAGMA foreign_keys").fetchone()[0]
            assert fk_status == 1, "Foreign key enforcement must be ON for this test to be valid"

            nonexistent_user_id = 999999

            with pytest.raises(sqlite3.IntegrityError):
                conn.execute(
                    """
                    INSERT INTO expenses (user_id, amount, category, date, description)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (nonexistent_user_id, 12.50, "Food", "2026-08-01", "Invalid FK test"),
                )
                conn.commit()
        finally:
            conn.close()

    def test_valid_expense_insert_succeeds_with_existing_user(self, initialized_db):
        conn = get_db()
        try:
            cursor = conn.execute(
                "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                ("Carol", "carol@example.com", "hash3"),
            )
            conn.commit()
            user_id = cursor.lastrowid

            conn.execute(
                """
                INSERT INTO expenses (user_id, amount, category, date, description)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user_id, 42.0, "Bills", "2026-08-02", "Electricity"),
            )
            conn.commit()

            expense = conn.execute(
                "SELECT * FROM expenses WHERE user_id = ?", (user_id,)
            ).fetchone()
            assert expense is not None
            assert expense["category"] == "Bills"
            assert expense["amount"] == 42.0
        finally:
            conn.close()
