"""
config.py — Centralised application configuration.

All environment-specific settings live here. Other modules import
from this file rather than defining their own magic values.
"""

import os

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, "database", "banking.db")

# ---------------------------------------------------------------------------
# Flask settings
# ---------------------------------------------------------------------------
# In production, override SECRET_KEY with a real random value via environment
# variable:  export SECRET_KEY="your-very-secret-key"
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")

DEBUG = os.environ.get("FLASK_DEBUG", "true").lower() == "true"

# ---------------------------------------------------------------------------
# Session settings
# ---------------------------------------------------------------------------
SESSION_COOKIE_HTTPONLY = True   # Prevent JavaScript access to session cookie
SESSION_COOKIE_SAMESITE = "Lax"  # Protect against CSRF for same-site requests

# ---------------------------------------------------------------------------
# Transaction limits
# ---------------------------------------------------------------------------
MAX_DEPOSIT_AMOUNT = 50_000.00
MAX_WITHDRAW_AMOUNT = 50_000.00
