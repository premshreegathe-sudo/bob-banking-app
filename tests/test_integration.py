"""
tests/test_integration.py — Integration tests using Flask's built-in test client.

These tests start a real Flask app wired to an in-memory SQLite database
and verify that HTTP requests produce the correct responses end-to-end.

Run:
    pytest tests/test_integration.py -v
"""

import sys
import os
import sqlite3
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from werkzeug.security import generate_password_hash


# ── App / client fixtures ────────────────────────────────────────────────────

@pytest.fixture(scope="function")
def app(monkeypatch, tmp_path):
    """Create a Flask test application with an isolated temporary database."""
    # Use a fresh temporary SQLite file per test
    db_path = str(tmp_path / "test_banking.db")
    monkeypatch.setenv("FLASK_DEBUG", "false")

    # Patch DATABASE_PATH before importing the app
    import BACKEND.config as cfg_module
    monkeypatch.setattr(cfg_module, "DATABASE_PATH", db_path)

    # Now import and create the app (init_db will use the patched path)
    from BACKEND.app import create_app
    flask_app = create_app()
    flask_app.config["TESTING"] = True
    flask_app.config["WTF_CSRF_ENABLED"] = False

    yield flask_app


@pytest.fixture()
def client(app):
    return app.test_client()


def _login(client, username, password):
    """Helper: submit the login form and return the response."""
    return client.post(
        "/login",
        data={"username": username, "password": password},
        follow_redirects=True,
    )


def _logout(client):
    return client.get("/logout", follow_redirects=True)


# ── Authentication tests ─────────────────────────────────────────────────────

class TestLogin:
    def test_get_login_renders_form(self, client):
        rv = client.get("/login")
        assert rv.status_code == 200
        assert b"Customer Login" in rv.data

    def test_valid_login_redirects_to_dashboard(self, client):
        rv = _login(client, "alice", "password123")
        assert rv.status_code == 200
        # "Welcome," heading and name appear in the dashboard page
        assert b"Alice Johnson" in rv.data
        assert b"Welcome" in rv.data

    def test_wrong_password_stays_on_login(self, client):
        rv = _login(client, "alice", "wrongpassword")
        assert rv.status_code == 401
        assert b"Invalid username or password" in rv.data

    def test_unknown_user_stays_on_login(self, client):
        rv = _login(client, "nobody", "password")
        assert rv.status_code == 401
        assert b"Invalid username or password" in rv.data

    def test_empty_form_stays_on_login(self, client):
        rv = _login(client, "", "")
        assert rv.status_code == 401

    def test_already_logged_in_redirects_to_dashboard(self, client):
        _login(client, "alice", "password123")
        rv = client.get("/login", follow_redirects=True)
        assert b"Alice Johnson" in rv.data
        assert b"Welcome" in rv.data


class TestLogout:
    def test_logout_clears_session(self, client):
        _login(client, "alice", "password123")
        rv = _logout(client)
        assert b"logged out" in rv.data.lower()

    def test_after_logout_dashboard_redirects_to_login(self, client):
        _login(client, "alice", "password123")
        _logout(client)
        rv = client.get("/dashboard", follow_redirects=True)
        assert b"Customer Login" in rv.data


# ── Route protection tests ───────────────────────────────────────────────────

class TestRouteProtection:
    def test_unauthenticated_dashboard_redirects(self, client):
        rv = client.get("/dashboard", follow_redirects=True)
        assert b"Customer Login" in rv.data

    def test_unauthenticated_deposit_redirects(self, client):
        rv = client.get("/deposit", follow_redirects=True)
        assert b"Customer Login" in rv.data

    def test_unauthenticated_withdraw_redirects(self, client):
        rv = client.get("/withdraw", follow_redirects=True)
        assert b"Customer Login" in rv.data


# ── Dashboard tests ──────────────────────────────────────────────────────────

class TestDashboard:
    def test_dashboard_shows_name_and_balance(self, client):
        _login(client, "alice", "password123")
        rv = client.get("/dashboard")
        assert rv.status_code == 200
        assert b"Alice Johnson" in rv.data
        assert b"5,000.00" in rv.data   # alice's seed balance — rendered by |currency filter

    def test_root_redirects_to_login(self, client):
        rv = client.get("/", follow_redirects=True)
        assert b"Customer Login" in rv.data


# ── Deposit tests ────────────────────────────────────────────────────────────

class TestDeposit:
    def _setup(self, client):
        _login(client, "alice", "password123")

    def test_valid_deposit_increases_balance(self, client):
        self._setup(client)
        rv = client.post("/deposit", data={"amount": "500"}, follow_redirects=True)
        assert rv.status_code == 200
        assert b"5,500.00" in rv.data   # 5000 + 500

    def test_deposit_success_message_shown(self, client):
        self._setup(client)
        rv = client.post("/deposit", data={"amount": "100"}, follow_redirects=True)
        assert b"Successfully deposited" in rv.data

    def test_zero_deposit_shows_error(self, client):
        self._setup(client)
        rv = client.post("/deposit", data={"amount": "0"}, follow_redirects=False)
        assert rv.status_code == 400

    def test_negative_deposit_shows_error(self, client):
        self._setup(client)
        rv = client.post("/deposit", data={"amount": "-100"}, follow_redirects=False)
        assert rv.status_code == 400

    def test_non_numeric_deposit_shows_error(self, client):
        self._setup(client)
        rv = client.post("/deposit", data={"amount": "abc"}, follow_redirects=False)
        assert rv.status_code == 400

    def test_empty_deposit_shows_error(self, client):
        self._setup(client)
        rv = client.post("/deposit", data={"amount": ""}, follow_redirects=False)
        assert rv.status_code == 400

    def test_get_deposit_renders_form(self, client):
        self._setup(client)
        rv = client.get("/deposit")
        assert rv.status_code == 200
        assert b"Deposit Funds" in rv.data


# ── Withdrawal tests ─────────────────────────────────────────────────────────

class TestWithdraw:
    def _setup(self, client):
        _login(client, "alice", "password123")

    def test_valid_withdrawal_decreases_balance(self, client):
        self._setup(client)
        rv = client.post("/withdraw", data={"amount": "1000"}, follow_redirects=True)
        assert rv.status_code == 200
        assert b"4,000.00" in rv.data   # 5000 - 1000

    def test_withdrawal_success_message_shown(self, client):
        self._setup(client)
        rv = client.post("/withdraw", data={"amount": "200"}, follow_redirects=True)
        assert b"Successfully withdrew" in rv.data

    def test_insufficient_funds_shows_error(self, client):
        self._setup(client)
        rv = client.post("/withdraw", data={"amount": "99999"}, follow_redirects=False)
        assert rv.status_code == 400

    def test_zero_withdrawal_shows_error(self, client):
        self._setup(client)
        rv = client.post("/withdraw", data={"amount": "0"}, follow_redirects=False)
        assert rv.status_code == 400

    def test_negative_withdrawal_shows_error(self, client):
        self._setup(client)
        rv = client.post("/withdraw", data={"amount": "-50"}, follow_redirects=False)
        assert rv.status_code == 400

    def test_exact_balance_withdrawal_succeeds(self, client):
        self._setup(client)
        rv = client.post("/withdraw", data={"amount": "5000"}, follow_redirects=True)
        assert b"0.00" in rv.data

    def test_get_withdraw_renders_form(self, client):
        self._setup(client)
        rv = client.get("/withdraw")
        assert rv.status_code == 200
        assert b"Withdraw Funds" in rv.data
        assert b"5,000.00" in rv.data   # current balance shown on form — rendered by |currency filter


# ── Error handler tests ──────────────────────────────────────────────────────

class TestErrorHandlers:
    def test_404_returns_custom_page(self, client):
        rv = client.get("/this-route-does-not-exist")
        assert rv.status_code == 404
        assert b"404" in rv.data
