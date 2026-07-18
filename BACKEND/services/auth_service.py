"""
services/auth_service.py — Authentication business logic.

This module does not know about HTTP requests or Flask routing.
It only knows about customers, passwords, and identity verification.
"""

import logging
from werkzeug.security import check_password_hash, generate_password_hash
from BACKEND.data import db

logger = logging.getLogger(__name__)


def verify_credentials(username: str, password: str) -> tuple[bool, dict | None, str]:
    """Verify *username* and *password* against the database.

    Returns:
        (True,  customer_row_as_dict, "")           on success
        (False, None,                 error_message) on failure

    Security note: the error message is always generic — it never reveals
    whether the username or the password was the invalid part.
    """
    GENERIC_ERROR = "Invalid username or password."

    if not username or not username.strip():
        return False, None, GENERIC_ERROR

    if not password:
        return False, None, GENERIC_ERROR

    row = db.get_customer_by_username(username.strip())
    if row is None:
        # Username not found — still return generic message
        logger.warning("Login attempt for unknown username: %s", username)
        return False, None, GENERIC_ERROR

    if not check_password_hash(row["password"], password):
        logger.warning("Failed login attempt for username: %s", username)
        return False, None, GENERIC_ERROR

    logger.info("Successful login for username: %s", username)
    return True, dict(row), ""


def hash_password(plain_text: str) -> str:
    """Return a secure hash of *plain_text*. Used during seeding / registration."""
    return generate_password_hash(plain_text)
