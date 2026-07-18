"""
routes/transactions.py â€” Deposit and withdrawal route handlers.

Routes:
    GET  /deposit   â€” render deposit form
    POST /deposit   â€” process deposit
    GET  /withdraw  â€” render withdrawal form
    POST /withdraw  â€” process withdrawal
"""

import logging
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from BACKEND.services import account_service

logger = logging.getLogger(__name__)

transactions_bp = Blueprint("transactions", __name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _require_login():
    """Return a redirect if the user is not authenticated, else None."""
    if "customer_id" not in session:
        flash("Please log in to continue.", "warning")
        return redirect(url_for("auth.login"))
    return None


# ---------------------------------------------------------------------------
# Deposit
# ---------------------------------------------------------------------------

@transactions_bp.route("/deposit", methods=["GET", "POST"])
def deposit():
    guard = _require_login()
    if guard:
        return guard

    if request.method == "POST":
        raw_amount = request.form.get("amount", "").strip()
        customer_id = session["customer_id"]

        success, message, _new_balance = account_service.deposit(customer_id, raw_amount)

        if success:
            flash(message, "success")
            return redirect(url_for("dashboard.dashboard"))   # POST-Redirect-GET
        else:
            flash(message, "danger")
            # Re-render form (do NOT redirect on error so the message is visible)
            return render_template("deposit.html"), 400

    # GET â€” show the deposit form
    return render_template("deposit.html")


# ---------------------------------------------------------------------------
# Withdraw
# ---------------------------------------------------------------------------

@transactions_bp.route("/withdraw", methods=["GET", "POST"])
def withdraw():
    guard = _require_login()
    if guard:
        return guard

    customer_id = session["customer_id"]
    balance = account_service.get_balance(customer_id)

    if request.method == "POST":
        raw_amount = request.form.get("amount", "").strip()

        # Validation check 1: amount field must not be empty
        if not raw_amount:
            flash("Amount is required", "danger")
            return render_template("withdraw.html", balance=balance), 400

        # Validation check 2: amount must be a positive number
        try:
            amount_value = float(raw_amount)
        except ValueError:
            amount_value = 0
        if amount_value <= 0:
            flash("Amount must be greater than zero", "danger")
            return render_template("withdraw.html", balance=balance), 400

        # Validation check 3: amount must not exceed current balance
        if amount_value > balance:
            flash("Insufficient funds", "danger")
            return render_template("withdraw.html", balance=balance), 400

        success, message, _new_balance = account_service.withdraw(customer_id, raw_amount)

        if success:
            flash(message, "success")
            return redirect(url_for("dashboard.dashboard"))   # POST-Redirect-GET
        else:
            flash(message, "danger")
            # Re-render with current balance so the user sees their limit
            return render_template("withdraw.html", balance=balance), 400

    # GET â€” show the withdrawal form with the current balance
    return render_template("withdraw.html", balance=balance)