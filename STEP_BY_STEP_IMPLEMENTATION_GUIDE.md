# Banking Web Application — Step-by-Step Implementation Guide

> **Reference:** [IMPLEMENTATION_PLAN.md](./IMPLEMENTATION_PLAN.md)
> **Document Type:** Developer Implementation Guide
> **Stack:** HTML · Bootstrap · Python Flask · SQLite

---

## Table of Contents

1. [Environment Setup](#1-environment-setup)
2. [Backend Implementation](#2-backend-implementation)
3. [Frontend Implementation](#3-frontend-implementation)
4. [Integration Steps](#4-integration-steps)
5. [Validation Rules](#5-validation-rules)
6. [Testing](#6-testing)
7. [Deployment](#7-deployment)

---

## 1. Environment Setup

### 1.1 Prerequisites

Before writing a single line of code, confirm the following are installed on your machine:

- **Python 3.8 or higher** — the runtime for the entire backend.
- **pip** — Python's package installer, bundled with modern Python distributions.
- A terminal / command prompt with permission to install packages.

Verify your Python version by running `python --version` or `python3 --version` in the terminal. The output should show `3.8.x` or higher.

---

### 1.2 Create the Project Folder Structure

Start by creating the top-level project directory and all sub-folders as described in the architecture plan. The two root-level folders are `FRONTEND` and `BACKEND`. Inside each, create the sub-folders exactly as outlined in the Folder Structure section of the Implementation Plan.

The reason for this separation is to keep concerns cleanly divided: the `FRONTEND` folder never contains Python, and the `BACKEND` folder never contains raw HTML pages.

**Folders to create:**

- `FRONTEND/templates/` — holds all HTML pages
- `FRONTEND/static/css/` — holds custom stylesheets
- `FRONTEND/static/img/` — holds images and icons
- `BACKEND/routes/` — holds one Python file per feature group
- `BACKEND/services/` — holds business logic files
- `BACKEND/data/` — holds the database access module
- `BACKEND/database/` — holds the `.db` file generated at runtime

---

### 1.3 Create and Activate a Virtual Environment

A virtual environment isolates your project's Python packages from other projects on the same machine. This prevents version conflicts and keeps the project self-contained.

**How it works conceptually:**

- Navigate your terminal into the `BACKEND` folder (or the project root — your choice, just be consistent).
- Create a new virtual environment. Python will create a hidden folder containing a private copy of the Python interpreter and an isolated package store.
- Activate the environment so that every `pip install` command from this point on installs packages only into this project, not system-wide.
- You will know activation is working because your terminal prompt will show the virtual environment's name in parentheses.

> **Important:** Always activate the virtual environment before running the application or installing new packages. When you close the terminal, the environment deactivates automatically.

---

### 1.4 Install Required Dependencies

With the virtual environment active, install the packages the project needs:

- **Flask** — the web framework that handles routing, request/response, sessions, and template rendering.
- **Werkzeug** — installed automatically as part of Flask. It provides the password hashing utilities you will use for storing credentials securely.

After installation, create a `requirements.txt` file by exporting the installed packages. This file allows anyone else (or a deployment server) to reproduce the exact environment by running a single install command against it.

At this stage, `requirements.txt` will contain Flask and its transitive dependencies (Werkzeug, Jinja2, Click, etc.).

---

### 1.5 Verify the Flask Installation

Before writing application code, do a quick sanity check: create a single-file throwaway Flask app with one route that returns a plain text response. Run it and open the URL in a browser. If you see the text, Flask is working correctly. Delete or discard the throwaway file — it was only for verification.

---

## 2. Backend Implementation

### 2.1 Configuration File (`config.py`)

The first real file to create is the configuration module. Its purpose is to centralise every setting that might change between environments (development vs. production) so that no magic values are scattered throughout the codebase.

**What it should hold:**

- **Secret key** — a random string that Flask uses to cryptographically sign session cookies. Without this, sessions are insecure. Set this to a long, random value. Never hard-code a production secret key in source code — use an environment variable instead.
- **Database path** — the absolute or relative file path to the SQLite `.db` file located in `BACKEND/database/`.
- **Debug flag** — a boolean that controls whether Flask shows detailed error pages. Set it to `True` in development and always `False` in production.

Think of `config.py` as the single source of truth for your application's settings. All other modules import from here rather than defining their own values.

---

### 2.2 Database Access Module (`data/db.py`)

This module is the only place in the entire application that is allowed to speak directly to the SQLite database. Every other module must go through functions defined here. This isolation means that if you ever switch databases, you only change one file.

**Responsibilities of this module:**

- **Open a connection** — provide a function that opens and returns a connection to the SQLite file. The path comes from the config module. Use Python's built-in `sqlite3` standard library — no third-party ORM is needed.
- **Close the connection** — always close the connection after each request to prevent resource leaks. Flask provides a teardown hook that runs after every request; register your connection-close logic there.
- **Initialise the database** — provide a function that creates the required tables if they do not already exist. This function is called once at application startup. It should be idempotent, meaning you can call it multiple times without error (use `CREATE TABLE IF NOT EXISTS` logic conceptually).
- **Seed initial data** — inside the same initialisation function, check whether any customer records exist. If the table is empty, insert a small set of pre-defined test customers with hashed passwords and starting balances. This gives you working test accounts without needing a separate seed script.

**Query functions to define here:**

- A function to look up a customer by username and return their full record.
- A function to retrieve the current balance for a given customer ID.
- A function to update the balance for a given customer ID.
- A function to insert a new transaction record (type, amount, customer ID, timestamp).

Each function should accept only plain Python values as arguments (strings, integers, floats) — never raw user input. This pattern naturally prevents SQL injection.

---

### 2.3 Authentication Service (`services/auth_service.py`)

This service contains the business logic for verifying identity. It does not know about HTTP requests or Flask — it only knows about customers, passwords, and truth.

**Functions to implement:**

- **`verify_credentials(username, password)`** — look up the customer record by username using the data module. If no record is found, return a failure result immediately (do not hint whether the username or password was wrong — always return a generic "invalid credentials" result for security). If a record is found, use Werkzeug's password checking utility to compare the submitted password against the stored hash. Return success with the customer record only if the hash comparison passes.
- **`hash_password(plain_text)`** — a utility used during database seeding to convert plain-text passwords into hashed values before storing them. Never store plain-text passwords.

---

### 2.4 Account Service (`services/account_service.py`)

This service handles all account-related business logic. It sits between the route handlers and the database module, ensuring that business rules are enforced before any data is read or written.

**Functions to implement:**

- **`get_balance(customer_id)`** — retrieve the current balance for the given customer from the database. Return it as a numeric value. The route handler will format it for display.
- **`deposit(customer_id, amount)`** — accept the customer ID and the requested deposit amount. Apply the business validation rules (see Section 5). If validation passes, calculate the new balance by adding the amount to the current balance, update the database, and record a deposit transaction entry. Return a success result.
- **`withdraw(customer_id, amount)`** — accept the customer ID and requested withdrawal amount. Apply validation rules (see Section 5). If validation passes, subtract the amount from the current balance, update the database, and record a withdrawal transaction entry. Return a success result. If validation fails (e.g., insufficient funds), return a descriptive failure result without modifying the database.

The service should return structured results (e.g., a tuple of `(success: bool, message: str)`) so that route handlers can cleanly decide what to flash to the user.

---

### 2.5 Authentication Routes (`routes/auth.py`)

This file maps login and logout URLs to their handler functions. Keep these handlers thin — their job is to bridge the HTTP world and the service layer, not to contain logic.

**Login route (`/login`):**

- **GET request** — the user is simply asking to see the login page. Render and return the login HTML template. If the user is already logged in (check the session), redirect them to the dashboard immediately instead of showing the form again.
- **POST request** — the user has submitted the login form. Extract the username and password from the form data. Call the auth service's `verify_credentials` function. If successful, store the customer's ID and name in the Flask session, then redirect to the dashboard. If it fails, flash an error message and re-render the login page.

**Logout route (`/logout`):**

- This is always a GET or POST. Clear the entire Flask session by calling `session.clear()`. Flash a goodbye message, then redirect to the login page.

---

### 2.6 Dashboard Route (`routes/dashboard.py`)

**Dashboard route (`/dashboard`):**

- Begin by checking whether the user is authenticated. If the session does not contain a logged-in customer ID, redirect to the login page immediately.
- Retrieve the customer's current balance by calling the account service using the customer ID stored in the session.
- Render the dashboard template and pass in the customer's name (from the session) and the formatted balance as template variables.
- The route only handles GET requests. There is nothing to submit from the dashboard itself.

---

### 2.7 Transaction Routes (`routes/transactions.py`)

**Deposit route (`/deposit`):**

- **GET** — show the deposit form. Protect with session check.
- **POST** — extract the amount from the form. Pass it to the account service's `deposit` function. Flash the returned message (success or error). Redirect back to the dashboard on success, or re-render the deposit form on failure. Never re-render after a successful write — always redirect (this is the Post-Redirect-Get pattern, which prevents duplicate form submissions on browser refresh).

**Withdraw route (`/withdraw`):**

- **GET** — show the withdrawal form. Protect with session check.
- **POST** — extract the amount from the form. Pass it to the account service's `withdraw` function. Follow the same flash-and-redirect pattern as the deposit route.

---

### 2.8 Application Entry Point (`app.py`)

This is the file you run to start the server. It ties everything together.

**What it does in order:**

1. Create the Flask application instance and tell it where to find templates (point to `FRONTEND/templates/`) and static files (point to `FRONTEND/static/`).
2. Load configuration from `config.py`.
3. Register the route blueprints from `routes/auth.py`, `routes/dashboard.py`, and `routes/transactions.py`. Blueprints are Flask's way of grouping related routes into separate files.
4. Call the database initialisation function to ensure tables and seed data exist before the first request is served.
5. Start the Flask development server when the file is run directly (the standard `if __name__ == '__main__'` guard).

---

### 2.9 Session Management

Flask sessions work by storing a signed, encrypted cookie in the user's browser. The server never stores session data itself — it only holds the secret key used to verify the cookie's authenticity.

**How to use sessions in this application:**

- After successful login, write the customer's ID and full name into the session dictionary.
- On every protected route, read the customer ID from the session. If the key is absent, the user is not logged in.
- On logout, call `session.clear()` to remove all session data. The cookie becomes invalid.

**Session protection pattern:** Rather than repeating the session check in every route function, define a helper function or a decorator that performs the check and redirects if needed. Apply this decorator to every route except the login page. This keeps the protection consistent and the route code clean.

---

### 2.10 Error Handling

Flask lets you register custom error handlers that run when a specific HTTP error code occurs.

**Errors to handle:**

- **404 Not Found** — render a simple "Page not found" HTML page rather than Flask's default technical error page.
- **500 Internal Server Error** — render a generic "Something went wrong" page. Log the error details server-side (using Python's built-in `logging` module) but never expose raw stack traces to the user.

For validation errors within routes (invalid form input, insufficient funds), do not raise HTTP exceptions. Instead, flash an error message and re-render the relevant form with the message displayed inline.

---

## 3. Frontend Implementation

### 3.1 Base Layout Template (`base.html`)

All pages in the application extend a single base template. This avoids repeating common HTML like the `<head>` block, navigation bar, and footer on every page.

**What the base template contains:**

- The full HTML5 boilerplate (`<!DOCTYPE html>`, `<html>`, `<head>`, `<body>`).
- A `<link>` to Bootstrap via CDN in the `<head>`. This gives every page access to Bootstrap's grid system and components without any build step.
- A link to the custom CSS file for project-specific overrides.
- A top navigation bar with the bank's name/logo on the left and a "Logout" link on the right (conditionally shown only when a user is logged in).
- A **flash message block** — a section that loops over Flask's flash messages and renders each one as a Bootstrap alert (green for success, red for danger). This block appears on every page automatically.
- A **content block** — a named placeholder that each child template fills with its own specific content.

---

### 3.2 Login Page (`login.html`)

The login page extends the base template and fills the content block with a login form.

**Layout and behaviour:**

- Centre the form on the page using Bootstrap's grid. A medium-width column (e.g., 6 of 12 columns) centred with offset or flexbox looks clean on both desktop and tablet.
- Use a Bootstrap card component to visually contain the form with a subtle border and padding.
- Include two input fields: one for username (text type) and one for password (password type, so the input is masked).
- Include a submit button labelled "Login" styled with a Bootstrap primary button class.
- The form's action should point to the `/login` URL and use the POST method.
- If a flash message is present (e.g., "Invalid credentials"), the base template's flash block will display it above the form automatically.
- If the user is already logged in, they should never see this page — the backend redirects them to the dashboard before the template is even rendered.

---

### 3.3 Dashboard Page (`dashboard.html`)

The dashboard is the home screen for authenticated users.

**Layout and behaviour:**

- Display a greeting at the top: "Welcome, [Customer Name]" using the name passed from the backend.
- Show the current balance in a visually prominent way — use a Bootstrap card or a large, bold text element. Format the balance as currency (e.g., `$1,250.00`).
- Provide two clearly labelled action buttons: "Deposit" (links to `/deposit`) and "Withdraw" (links to `/withdraw`). Use Bootstrap's button styles with distinct colours (e.g., green for deposit, orange for withdraw) to make them easy to distinguish.
- The logout link is already in the navigation bar from the base template, so no additional logout button is needed on this page.
- This page displays data — it has no form of its own.

---

### 3.4 Deposit Form (`deposit.html`)

The deposit page extends the base template and presents a single-field transaction form.

**Layout and behaviour:**

- Use a centred Bootstrap card, similar in style to the login page for visual consistency.
- Include one numeric input field labelled "Amount to Deposit". The input should accept only positive numbers. Use `type="number"` with a `min` attribute set to a small positive value (e.g., 0.01) to provide basic browser-level validation as a first line of defence.
- Include a submit button labelled "Deposit Funds".
- Include a "Back to Dashboard" link below the button for easy navigation.
- The form action points to `/deposit` with POST method.
- Success and error messages are handled by the base template's flash block.

---

### 3.5 Withdraw Form (`withdraw.html`)

The withdrawal page follows the same pattern as the deposit page, with minor differences.

**Layout and behaviour:**

- Display the customer's current balance at the top of the form (passed from the backend) so the user knows how much they can withdraw before submitting.
- Include one numeric input field labelled "Amount to Withdraw".
- Include a submit button labelled "Withdraw Funds".
- Include a "Back to Dashboard" link.
- Form action points to `/withdraw` with POST method.
- The same flash block handles all feedback messages.

---

### 3.6 Bootstrap Layout Principles

Apply the following Bootstrap conventions consistently across all pages:

- **Grid:** Use a 12-column grid. Forms should occupy a centred 6-column span on medium and larger screens, and full-width (12 columns) on small/mobile screens. Achieve this with responsive column classes.
- **Spacing:** Use Bootstrap margin and padding utility classes for consistent spacing between elements. Avoid writing custom CSS for spacing.
- **Cards:** Wrap forms and content panels in Bootstrap card components to give them a clean, elevated appearance.
- **Buttons:** Use semantic button colours — primary (blue) for neutral actions, success (green) for deposit, warning (orange) for withdraw, and danger (red) for any destructive or logout actions.
- **Alerts:** Flash messages should use Bootstrap's alert component with the appropriate contextual colour. Always include a dismiss button so the user can close the alert.
- **Responsive meta tag:** Ensure the base template includes the viewport meta tag so Bootstrap's responsive behaviour works correctly on mobile devices.

---

## 4. Integration Steps

### 4.1 Tell Flask Where to Find Templates and Static Files

By default, Flask looks for templates in a folder named `templates` and static files in a folder named `static` — both relative to where `app.py` lives. Since your templates are in `FRONTEND/templates/` and static files in `FRONTEND/static/`, you must tell Flask explicitly where to look when you create the application instance.

Pass the `template_folder` and `static_folder` arguments pointing to the correct paths when creating the Flask app object. Use Python's `os.path` utilities to construct absolute paths so the app works regardless of which directory it is launched from.

---

### 4.2 Register Blueprints

Blueprints are Flask's mechanism for organising routes across multiple files. Each routes file (`auth.py`, `dashboard.py`, `transactions.py`) defines a Blueprint object at the top, and you register all route functions with that Blueprint instead of directly with the app.

In `app.py`, import each Blueprint and register it with the main app instance. You can optionally assign a URL prefix to a Blueprint (e.g., `/auth` or `/account`) to namespace related routes, though for a small application using no prefix is equally valid.

After registration, Flask knows all available URLs and their corresponding handler functions.

---

### 4.3 Connect Flask to SQLite

The database connection lifecycle works as follows:

- When `app.py` starts, it calls the database initialisation function once. This creates the tables and seeds initial data if needed.
- For each incoming HTTP request, the data module's connection helper is called the first time a query is needed. The connection is stored on Flask's `g` object — a request-scoped context variable that lives only for the duration of a single request.
- After the request is fully handled and the response is sent, Flask calls the teardown function registered in `db.py`, which closes the connection.

This pattern ensures connections are never left open and never shared across requests, which is important for SQLite's concurrency model.

---

### 4.4 Connect HTML Forms to Flask Routes

Each HTML form must have two attributes that determine where and how data is sent:

- `action="/route-path"` — the URL the form submits to.
- `method="POST"` — for any operation that changes data (login, deposit, withdraw). Use `method="GET"` only for navigation, not data submission.

Each form input must have a `name` attribute. Flask reads submitted values by that name from the `request.form` dictionary. Make sure the names in your HTML forms exactly match the keys your Python route handlers expect to read.

---

### 4.5 Pass Data from Backend to Frontend

Flask uses the Jinja2 templating engine. When a route renders a template, it can pass a dictionary of variables. In the template, these variables are referenced using double-curly-brace syntax.

Plan which variables each template needs:

- **Login template:** No dynamic data needed beyond flash messages (handled by the base template).
- **Dashboard template:** Customer name, current balance.
- **Deposit template:** No data needed beyond flash messages.
- **Withdraw template:** Customer name, current balance (so the user can see their limit).

Always pass only what the template actually needs — do not pass entire database records to templates; extract only the specific fields required.

---

## 5. Validation Rules

### 5.1 Login Validation

Validation for login happens in two places, at different layers:

**Frontend (HTML form — first line of defence):**
- Both username and password fields should have the `required` attribute so the browser prevents empty form submission.
- No other client-side validation is needed for login.

**Backend (route handler + auth service — authoritative validation):**
- Strip whitespace from the submitted username before querying. A username that is only spaces is treated as empty.
- Check that both fields are non-empty after stripping. If either is blank, flash an error and re-render the form — do not even query the database.
- If both fields are present, pass them to the auth service. The service looks up the customer by username. If no customer is found, or if the password hash does not match, return the same generic error message in both cases: "Invalid username or password." Never indicate which part was wrong, as that leaks information.
- After a fixed number of failed attempts (optional, but good practice), consider temporarily locking the account or adding a delay. This is out of scope for phase one but worth noting.

---

### 5.2 Balance Validation

These rules are enforced in the account service layer before any database write occurs:

- The account balance must never go below zero. This is a hard constraint enforced in the withdraw logic.
- When fetching a balance, if no record is found for the given customer ID, treat this as an application error (the customer ID in the session should always correspond to a valid record). Log the anomaly and return a safe default rather than crashing.
- Balance values are stored and manipulated as floating-point numbers (or, for higher precision requirements, as integers representing cents). Decide on one representation and use it consistently throughout the codebase.

---

### 5.3 Deposit Validation

Enforce these rules in the account service before processing:

| Rule | Check | Error Message |
|---|---|---|
| Amount is present | The submitted field is not empty | "Please enter an amount." |
| Amount is numeric | The value can be converted to a number without error | "Amount must be a valid number." |
| Amount is positive | The numeric value is greater than zero | "Deposit amount must be greater than zero." |
| Amount is reasonable | Optionally set a maximum single-deposit limit (e.g., $50,000) | "Amount exceeds the single transaction limit." |

If any rule fails, return a failure result with the specific error message and do not modify the balance.

---

### 5.4 Withdrawal Validation

Enforce these rules in the account service before processing:

| Rule | Check | Error Message |
|---|---|---|
| Amount is present | The submitted field is not empty | "Please enter an amount." |
| Amount is numeric | The value can be converted to a number without error | "Amount must be a valid number." |
| Amount is positive | The numeric value is greater than zero | "Withdrawal amount must be greater than zero." |
| Sufficient funds | The amount does not exceed the current balance | "Insufficient funds. Your available balance is $X." |

Include the current balance in the insufficient-funds message so the user knows their limit immediately.

---

## 6. Testing

### 6.1 Unit Tests

Unit tests verify individual functions in isolation, without running a web server or touching a real database. Use Python's built-in `unittest` module or the `pytest` framework.

**What to unit test:**

| Target | What to verify |
|---|---|
| `auth_service.verify_credentials` | Returns success with correct credentials; returns failure with wrong password; returns failure with unknown username. |
| `auth_service.hash_password` | Returns a string that is not equal to the input; the hash can be verified with the companion check function. |
| `account_service.deposit` | Increases the balance by the correct amount; records a transaction; rejects zero and negative amounts. |
| `account_service.withdraw` | Decreases the balance correctly; rejects amounts exceeding the balance; rejects zero and negative amounts. |
| Input parsing / conversion | Submitting `"abc"` as an amount is rejected; submitting `"  50  "` is correctly trimmed and parsed as 50. |

**Testing strategy for services:** In unit tests, replace (mock) the database functions with simple in-memory substitutes so tests run fast and do not touch the filesystem.

---

### 6.2 Integration Tests

Integration tests verify that multiple components work together correctly — specifically that routes, services, and the database interact as expected.

Flask provides a built-in test client that lets you simulate HTTP requests without starting a real server.

**What to integration test:**

| Flow | What to verify |
|---|---|
| Login with valid credentials | Response redirects to `/dashboard`; session contains customer ID. |
| Login with invalid credentials | Response re-renders login page; flash message is present; session is empty. |
| Access `/dashboard` without login | Response redirects to `/login`. |
| Deposit valid amount | Balance increases; flash success message; redirected to dashboard. |
| Deposit invalid amount (negative) | Balance unchanged; flash error message displayed. |
| Withdraw within balance | Balance decreases correctly; success message shown. |
| Withdraw exceeding balance | Balance unchanged; "Insufficient funds" message shown. |
| Logout | Session is cleared; subsequent visit to `/dashboard` redirects to login. |

Use a separate, in-memory SQLite database for integration tests so tests are isolated and fast. Re-initialise and re-seed the test database before each test run.

---

### 6.3 Manual Testing Checklist

After automated tests pass, perform these manual checks in a real browser to catch UI and user experience issues that automated tests cannot detect:

**Authentication:**
- [ ] Opening the app in a fresh browser tab shows the login page.
- [ ] Submitting the login form with empty fields shows a validation message (browser-level).
- [ ] Logging in with a wrong password shows an error message on the login page.
- [ ] Logging in with correct credentials redirects to the dashboard.
- [ ] Navigating directly to `/dashboard` without logging in redirects to login.

**Dashboard:**
- [ ] The customer's name is displayed correctly after login.
- [ ] The balance is displayed and formatted as currency.
- [ ] Deposit and Withdraw buttons are visible and link to the correct pages.

**Deposit:**
- [ ] Submitting the deposit form with no amount shows a validation message.
- [ ] Submitting a negative or zero amount shows a backend error message.
- [ ] Submitting a valid amount redirects to the dashboard with the new balance visible.
- [ ] The success flash message appears on the dashboard after a successful deposit.

**Withdrawal:**
- [ ] The current balance is shown on the withdrawal form.
- [ ] Submitting an amount exceeding the balance shows "Insufficient funds."
- [ ] Submitting a valid amount redirects to the dashboard with the reduced balance.

**Logout:**
- [ ] Clicking logout clears the session and shows the login page.
- [ ] Pressing the browser Back button after logout does not restore the session or show protected pages.

**Responsive layout:**
- [ ] Resize the browser to a narrow width (simulate tablet/mobile). All pages remain usable and no content overflows.

---

## 7. Deployment

### 7.1 Run Locally (Development)

Running the application locally is straightforward:

1. Open a terminal and navigate to the `BACKEND` folder.
2. Activate the virtual environment.
3. Run `app.py` using Python. Flask's built-in development server will start and print the local URL (typically `http://127.0.0.1:5000`).
4. Open that URL in a browser.

The development server automatically reloads when you save changes to Python files (when debug mode is enabled). This makes the edit-save-refresh cycle fast during development.

> **Important:** Flask's built-in development server is not designed for production use. It handles only one request at a time and is not hardened for security.

---

### 7.2 Environment Variables for Sensitive Settings

Never hard-code the Flask secret key or any sensitive value in source code when deploying beyond localhost.

The correct pattern is:

- Read the secret key from an environment variable at startup in `config.py`.
- Set the environment variable in the deployment environment (a `.env` file for local development, or the server's environment configuration for production).
- Add `.env` to `.gitignore` so secrets are never committed to version control.

---

### 7.3 Production Considerations

When moving beyond local development, the following changes are necessary:

| Concern | Development Approach | Production Recommendation |
|---|---|---|
| **Web Server** | Flask built-in dev server | Use a production WSGI server such as Gunicorn or Waitress |
| **HTTPS** | HTTP on localhost | Serve over HTTPS using a reverse proxy (e.g., Nginx) with a valid TLS certificate |
| **Secret Key** | Hard-coded string (acceptable for dev only) | Generate a cryptographically random key; store in environment variable |
| **Debug Mode** | `DEBUG = True` | Always `DEBUG = False` in production |
| **Database** | SQLite file on local disk | SQLite is acceptable for low-traffic production; for higher scale, migrate to PostgreSQL |
| **Static Files** | Served by Flask | Serve static files from the reverse proxy or a CDN for better performance |
| **Logging** | Console output | Write logs to a file or a log aggregation service for observability |
| **Error Pages** | Flask default debug pages | Custom 404 and 500 templates (already handled in Section 2.10) |

---

### 7.4 Pre-Deployment Checklist

Before making the application accessible to real users:

- [ ] `DEBUG = False` is set in the configuration.
- [ ] The Flask secret key is a long, random value read from an environment variable.
- [ ] All test/seed customer passwords are changed or test accounts are removed.
- [ ] The application has been tested end-to-end in the production-like environment.
- [ ] The SQLite database file is not publicly accessible via a URL (it should be outside the web root).
- [ ] HTTPS is configured and HTTP traffic is redirected to HTTPS.
- [ ] Application logs are being captured and stored.

---

*This guide provides implementation logic and instructions in plain English. It does not contain source code. Refer to the [IMPLEMENTATION_PLAN.md](./IMPLEMENTATION_PLAN.md) for architectural context.*
