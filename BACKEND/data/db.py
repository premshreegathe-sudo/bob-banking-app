"""
data/db.py — SQLite data-access layer.

This is the ONLY module allowed to touch the database directly.
All other modules call the functions defined here.

Connection lifecycle:
  - A connection is opened on first use within a request and stored on
    Flask's `g` object (request-scoped context).
  - Flask's teardown_appcontext hook closes the connection after each request.
"""

import sqlite3
import os
import logging
from flask import g
from werkzeug.security import generate_password_hash

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Connection helpers
# ---------------------------------------------------------------------------

def get_db():
    """Return the SQLite connection for the current request context.
    Opens a new connection if one does not already exist on `g`."""
    if "db" not in g:
        from BACKEND.config import DATABASE_PATH  # imported here to avoid circular import at module load
        g.db = sqlite3.connect(
            DATABASE_PATH,
            detect_types=sqlite3.PARSE_DECLTYPES,
        )
        g.db.row_factory = sqlite3.Row   # rows accessible as dicts / by column name
        g.db.execute("PRAGMA journal_mode=WAL")   # better concurrent read performance
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(exception=None):
    """Close the database connection at the end of the request."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_app(app):
    """Register the teardown hook with the Flask application."""
    app.teardown_appcontext(close_db)


# ---------------------------------------------------------------------------
# Schema initialisation & seeding
# ---------------------------------------------------------------------------

def init_db():
    """Create tables and seed initial data if the database is empty.

    This function is idempotent — safe to call on every startup.
    """
    from BACKEND.config import DATABASE_PATH

    # Ensure the database directory exists
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)

    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    cursor = conn.cursor()

    # --- customers table ---------------------------------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            username   TEXT    NOT NULL UNIQUE,
            full_name  TEXT    NOT NULL,
            password   TEXT    NOT NULL,
            balance    REAL    NOT NULL DEFAULT 0.0
                                CHECK (balance >= 0),
            created_at TEXT    NOT NULL DEFAULT (datetime('now'))
        )
    """)

    # --- transactions table -----------------------------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            type        TEXT    NOT NULL CHECK (type IN ('deposit', 'withdrawal')),
            amount      REAL    NOT NULL CHECK (amount > 0),
            balance_after REAL  NOT NULL,
            created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        )
    """)

    conn.commit()

    # --- seed initial customers (only if table is empty) ------------------
    count = cursor.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
    if count == 0:
        seed_customers = [
            ("alice",   "Alice Johnson",  "password123",  5000.00),
            ("bob",     "Bob Smith",      "securepass",   2500.00),
            ("charlie", "Charlie Brown",  "mypassword",   10000.00),
        ]
        for username, full_name, plain_password, balance in seed_customers:
            hashed = generate_password_hash(plain_password)
            cursor.execute(
                "INSERT INTO customers (username, full_name, password, balance) VALUES (?, ?, ?, ?)",
                (username, full_name, hashed, balance),
            )
        conn.commit()
        logger.info("Database seeded with %d test customers.", len(seed_customers))

    conn.close()
    logger.info("Database initialised at %s", DATABASE_PATH)


# ---------------------------------------------------------------------------
# Customer queries
# ---------------------------------------------------------------------------

def get_customer_by_username(username: str):
    """Return the customer row matching *username*, or None if not found."""
    return get_db().execute(
        "SELECT * FROM customers WHERE username = ?", (username,)
    ).fetchone()


def get_customer_by_id(customer_id: int):
    """Return the customer row matching *customer_id*, or None if not found."""
    return get_db().execute(
        "SELECT * FROM customers WHERE id = ?", (customer_id,)
    ).fetchone()


def get_balance(customer_id: int) -> float:
    """Return the current balance for *customer_id*."""
    row = get_db().execute(
        "SELECT balance FROM customers WHERE id = ?", (customer_id,)
    ).fetchone()
    if row is None:
        logger.error("get_balance: no customer found for id=%s", customer_id)
        return 0.0
    return float(row["balance"])


# ---------------------------------------------------------------------------
# Balance update
# ---------------------------------------------------------------------------

def update_balance(customer_id: int, new_balance: float) -> None:
    """Persist *new_balance* for the given customer. Raises on constraint violation."""
    db = get_db()
    db.execute(
        "UPDATE customers SET balance = ? WHERE id = ?",
        (new_balance, customer_id),
    )
    db.commit()


# ---------------------------------------------------------------------------
# Transaction logging
# ---------------------------------------------------------------------------

def record_transaction(customer_id: int, transaction_type: str, amount: float, balance_after: float) -> None:
    """Insert a transaction record for audit purposes."""
    db = get_db()
    db.execute(
        """INSERT INTO transactions (customer_id, type, amount, balance_after)
           VALUES (?, ?, ?, ?)""",
        (customer_id, transaction_type, amount, balance_after),
    )
    db.commit()


def get_recent_transactions(customer_id: int, limit: int = 5):
    """Return the *limit* most recent transactions for a customer, newest first."""
    return get_db().execute(
        """SELECT type, amount, balance_after, created_at
           FROM transactions
           WHERE customer_id = ?
           ORDER BY created_at DESC
           LIMIT ?""",
        (customer_id, limit),
    ).fetchall()
