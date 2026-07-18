"""
routes/dashboard.py — Dashboard route handler.

Routes:
    GET /dashboard — display the authenticated customer's account summary
"""

import logging
from flask import Blueprint, render_template, redirect, url_for, session
from BACKEND.services import account_service
from BACKEND.data import db

logger = logging.getLogger(__name__)

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
def dashboard():
    if "customer_id" not in session:
        return redirect(url_for("auth.login"))

    customer_id = session["customer_id"]
    balance = account_service.get_balance(customer_id)
    recent_transactions = db.get_recent_transactions(customer_id, limit=5)

    return render_template(
        "dashboard.html",
        customer_name=session["customer_name"],
        balance=balance,
        transactions=recent_transactions,
    )
