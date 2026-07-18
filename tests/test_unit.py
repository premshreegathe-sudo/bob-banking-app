"""
tests/test_unit.py — Unit tests for service layer functions.

These tests run against an in-memory SQLite database and do NOT start
a Flask dev server. All database calls are made through a real (but
isolated) test DB so we verify real SQL behaviour, not mocks.

Run:
    pytest tests/test_unit.py -v
"""

import sys
import os
import sqlite3
import pytest

# Make BACKEND importable when running from the project root
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from werkzeug.security import generate_password_hash

# ── Fixtures ────────────────────────────────────────────────────────────────

@pytest.fixture()
def in_memory_db(monkeypatch):
    """Create a fresh in-memory SQLite database and patch db.get_db() to use it."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    # Create schema
    conn.executescript("""
        CREATE TABLE customers (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            username   TEXT    NOT NULL UNIQUE,
            full_name  TEXT    NOT NULL,
            password   TEXT    NOT NULL,
            balance    REAL    NOT NULL DEFAULT 0.0 CHECK (balance >= 0),
            created_at TEXT    NOT NULL DEFAULT (datetime('now'))
        );
        CREATE TABLE transactions (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id   INTEGER NOT NULL,
            type          TEXT    NOT NULL CHECK (type IN ('deposit', 'withdrawal')),
            amount        REAL    NOT NULL CHECK (amount > 0),
            balance_after REAL    NOT NULL,
            created_at    TEXT    NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        );
    """)

    # Seed one customer
    conn.execute(
        "INSERT INTO customers (username, full_name, password, balance) VALUES (?, ?, ?, ?)",
        ("testuser", "Test User", generate_password_hash("correct-password"), 1000.0),
    )
    conn.commit()

    # Patch db.get_db to return our in-memory connection
    from BACKEND.data import db as db_module
    monkeypatch.setattr(db_module, "get_db", lambda: conn)

    yield conn
    conn.close()


# ── auth_service tests ───────────────────────────────────────────────────────

class TestVerifyCredentials:
    def test_correct_credentials_returns_success(self, in_memory_db):
        from BACKEND.services.auth_service import verify_credentials
        success, customer, msg = verify_credentials("testuser", "correct-password")
        assert success is True
        assert customer is not None
        assert customer["username"] == "testuser"
        assert msg == ""

    def test_wrong_password_returns_failure(self, in_memory_db):
        from BACKEND.services.auth_service import verify_credentials
        success, customer, msg = verify_credentials("testuser", "wrong-password")
        assert success is False
        assert customer is None
        assert msg != ""

    def test_unknown_username_returns_failure(self, in_memory_db):
        from BACKEND.services.auth_service import verify_credentials
        success, customer, msg = verify_credentials("nobody", "password")
        assert success is False
        assert customer is None
        # Must not reveal whether the username was the bad part
        assert msg == "Invalid username or password."

    def test_empty_username_returns_failure(self, in_memory_db):
        from BACKEND.services.auth_service import verify_credentials
        success, _, _ = verify_credentials("", "password")
        assert success is False

    def test_empty_password_returns_failure(self, in_memory_db):
        from BACKEND.services.auth_service import verify_credentials
        success, _, _ = verify_credentials("testuser", "")
        assert success is False


class TestHashPassword:
    def test_hash_differs_from_plain(self):
        from BACKEND.services.auth_service import hash_password
        plain = "my-plain-password"
        hashed = hash_password(plain)
        assert hashed != plain

    def test_hash_is_verifiable(self):
        from BACKEND.services.auth_service import hash_password
        from werkzeug.security import check_password_hash
        plain = "verifiable-password"
        hashed = hash_password(plain)
        assert check_password_hash(hashed, plain) is True


# ── account_service tests ────────────────────────────────────────────────────

class TestGetBalance:
    def test_returns_correct_balance(self, in_memory_db):
        from BACKEND.services.account_service import get_balance
        balance = get_balance(1)
        assert balance == 1000.0


class TestDeposit:
    def test_valid_deposit_increases_balance(self, in_memory_db):
        from BACKEND.services.account_service import deposit
        success, msg, new_balance = deposit(1, "250.00")
        assert success is True
        assert new_balance == 1250.0
        assert "$250.00" in msg

    def test_deposit_records_transaction(self, in_memory_db):
        from BACKEND.services.account_service import deposit
        deposit(1, "100")
        row = in_memory_db.execute(
            "SELECT * FROM transactions WHERE customer_id=1 AND type='deposit'"
        ).fetchone()
        assert row is not None
        assert row["amount"] == 100.0

    def test_zero_deposit_fails(self, in_memory_db):
        from BACKEND.services.account_service import deposit
        success, msg, _ = deposit(1, "0")
        assert success is False
        assert "greater than zero" in msg

    def test_negative_deposit_fails(self, in_memory_db):
        from BACKEND.services.account_service import deposit
        success, msg, _ = deposit(1, "-50")
        assert success is False

    def test_non_numeric_deposit_fails(self, in_memory_db):
        from BACKEND.services.account_service import deposit
        success, msg, _ = deposit(1, "abc")
        assert success is False
        assert "valid number" in msg

    def test_empty_deposit_fails(self, in_memory_db):
        from BACKEND.services.account_service import deposit
        success, msg, _ = deposit(1, "")
        assert success is False
        assert "enter an amount" in msg.lower()

    def test_over_limit_deposit_fails(self, in_memory_db):
        from BACKEND.services.account_service import deposit
        success, msg, _ = deposit(1, "99999999")
        assert success is False
        assert "limit" in msg.lower()


class TestWithdraw:
    def test_valid_withdrawal_decreases_balance(self, in_memory_db):
        from BACKEND.services.account_service import withdraw
        success, msg, new_balance = withdraw(1, "200.00")
        assert success is True
        assert new_balance == 800.0
        assert "$200.00" in msg

    def test_withdrawal_records_transaction(self, in_memory_db):
        from BACKEND.services.account_service import withdraw
        withdraw(1, "150")
        row = in_memory_db.execute(
            "SELECT * FROM transactions WHERE customer_id=1 AND type='withdrawal'"
        ).fetchone()
        assert row is not None
        assert row["amount"] == 150.0

    def test_insufficient_funds_fails(self, in_memory_db):
        from BACKEND.services.account_service import withdraw
        success, msg, _ = withdraw(1, "5000.00")
        assert success is False
        assert "Insufficient funds" in msg
        # Must include current balance in error message
        assert "$1,000.00" in msg

    def test_zero_withdrawal_fails(self, in_memory_db):
        from BACKEND.services.account_service import withdraw
        success, msg, _ = withdraw(1, "0")
        assert success is False
        assert "greater than zero" in msg

    def test_negative_withdrawal_fails(self, in_memory_db):
        from BACKEND.services.account_service import withdraw
        success, _, _ = withdraw(1, "-10")
        assert success is False

    def test_non_numeric_withdrawal_fails(self, in_memory_db):
        from BACKEND.services.account_service import withdraw
        success, msg, _ = withdraw(1, "hello")
        assert success is False
        assert "valid number" in msg

    def test_exact_balance_withdrawal_succeeds(self, in_memory_db):
        from BACKEND.services.account_service import withdraw
        success, _, new_balance = withdraw(1, "1000.00")
        assert success is True
        assert new_balance == 0.0
