"""
services/account_service.py — Account and transaction business logic.

All balance rules are enforced here before any database write occurs.
Route handlers call these functions and receive a structured result tuple.
"""

import logging
from BACKEND.data import db
from BACKEND.config import MAX_DEPOSIT_AMOUNT, MAX_WITHDRAW_AMOUNT

logger = logging.getLogger(__name__)

# Result tuple type alias (for documentation clarity):
#   (success: bool, message: str, new_balance: float | None)


def get_balance(customer_id: int) -> float:
    """Retrieve and return the current balance for *customer_id*."""
    return db.get_balance(customer_id)


def deposit(customer_id: int, raw_amount) -> tuple[bool, str, float | None]:
    """Validate and apply a deposit of *raw_amount* to the customer's account.

    Args:
        customer_id: The authenticated customer's ID.
        raw_amount:  The raw value submitted from the form (string or number).

    Returns:
        (True,  success_message, new_balance)  on success
        (False, error_message,   None)          on validation failure
    """
    # --- Parse & validate amount ------------------------------------------
    amount, error = _parse_amount(raw_amount)
    if error:
        return False, error, None

    if amount <= 0:
        return False, "Deposit amount must be greater than zero.", None

    if amount > MAX_DEPOSIT_AMOUNT:
        return False, f"Amount exceeds the single transaction limit of ${MAX_DEPOSIT_AMOUNT:,.2f}.", None

    # --- Apply business logic ---------------------------------------------
    current_balance = db.get_balance(customer_id)
    new_balance = round(current_balance + amount, 2)

    db.update_balance(customer_id, new_balance)
    db.record_transaction(customer_id, "deposit", amount, new_balance)

    logger.info("Deposit: customer_id=%s amount=%.2f new_balance=%.2f", customer_id, amount, new_balance)
    return True, f"Successfully deposited ${amount:,.2f}. New balance: ${new_balance:,.2f}.", new_balance


def withdraw(customer_id: int, raw_amount) -> tuple[bool, str, float | None]:
    """Validate and apply a withdrawal of *raw_amount* from the customer's account.

    Args:
        customer_id: The authenticated customer's ID.
        raw_amount:  The raw value submitted from the form (string or number).

    Returns:
        (True,  success_message, new_balance)  on success
        (False, error_message,   None)          on validation failure
    """
    # --- Parse & validate amount ------------------------------------------
    amount, error = _parse_amount(raw_amount)
    if error:
        return False, error, None

    if amount <= 0:
        return False, "Withdrawal amount must be greater than zero.", None

    if amount > MAX_WITHDRAW_AMOUNT:
        return False, f"Amount exceeds the single transaction limit of ${MAX_WITHDRAW_AMOUNT:,.2f}.", None

    # --- Sufficient funds check -------------------------------------------
    current_balance = db.get_balance(customer_id)
    if amount > current_balance:
        return (
            False,
            f"Insufficient funds. Your available balance is ${current_balance:,.2f}.",
            None,
        )

    # --- Apply business logic ---------------------------------------------
    new_balance = round(current_balance - amount, 2)

    db.update_balance(customer_id, new_balance)
    db.record_transaction(customer_id, "withdrawal", amount, new_balance)

    logger.info("Withdrawal: customer_id=%s amount=%.2f new_balance=%.2f", customer_id, amount, new_balance)
    return True, f"Successfully withdrew ${amount:,.2f}. New balance: ${new_balance:,.2f}.", new_balance


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _parse_amount(raw_amount) -> tuple[float | None, str | None]:
    """Convert *raw_amount* to a float.

    Returns:
        (float_value, None)     on success
        (None,        error_msg) on failure
    """
    if raw_amount is None or str(raw_amount).strip() == "":
        return None, "Please enter an amount."

    try:
        value = float(str(raw_amount).strip())
    except (ValueError, TypeError):
        return None, "Amount must be a valid number."

    return value, None
