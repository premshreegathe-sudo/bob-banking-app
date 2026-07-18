"""
app.py — Flask application entry point.

Responsibilities:
  1. Create the Flask instance pointing at the FRONTEND folder for templates & static files.
  2. Load configuration from config.py.
  3. Register Blueprints for all route groups.
  4. Register the database teardown hook.
  5. Initialise the database (create tables + seed) before first request.
  6. Register custom 404 and 500 error handlers.
  7. Expose the app for a WSGI server (gunicorn / waitress) and for the
     Flask dev server when run directly.
"""

import os
import logging
from flask import Flask, render_template, redirect, url_for

# ---------------------------------------------------------------------------
# Logging (configure early so every imported module can use it)
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "..", "FRONTEND")


# ---------------------------------------------------------------------------
# Application factory
# ---------------------------------------------------------------------------

def create_app() -> Flask:
    """Create and configure the Flask application instance."""

    app = Flask(
        __name__,
        template_folder=os.path.join(FRONTEND_DIR, "templates"),
        static_folder=os.path.join(FRONTEND_DIR, "static"),
    )

    # --- Load configuration -----------------------------------------------
    from BACKEND.config import SECRET_KEY, DEBUG, SESSION_COOKIE_HTTPONLY, SESSION_COOKIE_SAMESITE
    app.config["SECRET_KEY"] = SECRET_KEY
    app.config["DEBUG"] = DEBUG
    app.config["SESSION_COOKIE_HTTPONLY"] = SESSION_COOKIE_HTTPONLY
    app.config["SESSION_COOKIE_SAMESITE"] = SESSION_COOKIE_SAMESITE

    # --- Register database teardown hook ----------------------------------
    from BACKEND.data.db import init_app as db_init_app
    db_init_app(app)

    # --- Register Blueprints ----------------------------------------------
    from BACKEND.routes.auth import auth_bp
    from BACKEND.routes.dashboard import dashboard_bp
    from BACKEND.routes.transactions import transactions_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(transactions_bp)

    # --- Custom Jinja2 filters -------------------------------------------
    @app.template_filter("currency")
    def currency_filter(value):
        """Format a number as a currency string with thousands separator."""
        try:
            return f"{float(value):,.2f}"
        except (TypeError, ValueError):
            return "0.00"

    # --- Root redirect ----------------------------------------------------
    @app.route("/")
    def index():
        return redirect(url_for("auth.login"))

    # --- Custom error handlers -------------------------------------------
    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(error):
        logger.exception("Internal server error: %s", error)
        return render_template("errors/500.html"), 500

    # --- Initialise database (tables + seed) on first startup ------------
    with app.app_context():
        from BACKEND.data.db import init_db
        init_db()
        logger.info("Application startup complete.")

    return app


# ---------------------------------------------------------------------------
# Run directly (development only)
# ---------------------------------------------------------------------------

app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=app.config["DEBUG"])
