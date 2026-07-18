"""
routes/auth.py — Login and logout route handlers.

Routes:
    GET  /login   — render the login form
    POST /login   — process login form submission
    GET  /logout  — clear session and redirect to login
"""

import logging
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from BACKEND.services import auth_service

logger = logging.getLogger(__name__)

auth_bp = Blueprint("auth", __name__)


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    # Already logged in → skip the login page
    if "customer_id" in session:
        return redirect(url_for("dashboard.dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        success, customer, error_msg = auth_service.verify_credentials(username, password)

        if success:
            # Store minimal session data — never store the full customer record
            session.clear()                           # regenerate session on login
            session["customer_id"] = customer["id"]
            session["customer_name"] = customer["full_name"]
            session.permanent = False                 # session ends when browser closes
            flash(f"Welcome back, {customer['full_name']}!", "success")
            logger.info("Session started for customer_id=%s", customer["id"])
            return redirect(url_for("dashboard.dashboard"))

        # Authentication failed
        flash(error_msg, "danger")
        return render_template("login.html"), 401

    # GET — just show the form
    return render_template("login.html")


# ---------------------------------------------------------------------------
# Logout
# ---------------------------------------------------------------------------

@auth_bp.route("/logout")
def logout():
    customer_name = session.get("customer_name", "")
    session.clear()
    flash("You have been logged out successfully.", "info")
    logger.info("Session cleared for customer: %s", customer_name)
    return redirect(url_for("auth.login"))
