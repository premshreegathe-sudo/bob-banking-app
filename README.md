# SecureBank — Banking Web Application

A lightweight full-stack banking web application built with:

- **Frontend:** HTML5 + Bootstrap 5 (Jinja2 templates)
- **Backend:** Python Flask
- **Database:** SQLite (zero-config, file-based)

---

## Features

| Feature | Route |
|---|---|
| Customer Login | `GET/POST /login` |
| Dashboard (balance + recent transactions) | `GET /dashboard` |
| Deposit Funds | `GET/POST /deposit` |
| Withdraw Funds | `GET/POST /withdraw` |
| Logout | `GET /logout` |

---

## Project Structure

```
banking-workshop/
├── BACKEND/
│   ├── app.py               ← Flask entry point
│   ├── config.py            ← All configuration settings
│   ├── routes/
│   │   ├── auth.py          ← /login, /logout
│   │   ├── dashboard.py     ← /dashboard
│   │   └── transactions.py  ← /deposit, /withdraw
│   ├── services/
│   │   ├── auth_service.py      ← credential verification
│   │   └── account_service.py   ← deposit/withdraw logic
│   ├── data/
│   │   └── db.py            ← SQLite access layer
│   └── database/
│       └── banking.db       ← auto-created on first run
├── FRONTEND/
│   ├── templates/
│   │   ├── base.html
│   │   ├── login.html
│   │   ├── dashboard.html
│   │   ├── deposit.html
│   │   ├── withdraw.html
│   │   └── errors/
│   │       ├── 404.html
│   │       └── 500.html
│   └── static/
│       └── css/
│           └── custom.css
├── tests/
│   ├── conftest.py
│   ├── test_unit.py
│   └── test_integration.py
├── requirements.txt
└── README.md
```

---

## Quick Start

### 1 — Clone / open the project

```bash
cd banking-workshop
```

### 2 — Create and activate a virtual environment

```bash
# Windows (PowerShell)
python -m venv .venv
.venv\Scripts\Activate.ps1

# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
```

### 3 — Install dependencies

```bash
pip install -r requirements.txt
```

### 4 — Run the application

```bash
python BACKEND/app.py
```

The server starts at **http://127.0.0.1:5000**

The SQLite database is created automatically at `BACKEND/database/banking.db` on first run.

---

## Demo Accounts

| Username | Password | Starting Balance |
|---|---|---|
| `alice` | `password123` | $5,000.00 |
| `bob` | `securepass` | $2,500.00 |
| `charlie` | `mypassword` | $10,000.00 |

---

## Running Tests

```bash
# Install pytest if not already installed
pip install pytest

# Run all tests
pytest tests/ -v

# Run unit tests only
pytest tests/test_unit.py -v

# Run integration tests only
pytest tests/test_integration.py -v
```

---

## Configuration

Settings are controlled through `BACKEND/config.py` and can be overridden via environment variables:

| Variable | Default | Purpose |
|---|---|---|
| `SECRET_KEY` | `dev-secret-key-...` | Flask session signing key — **change in production** |
| `FLASK_DEBUG` | `true` | Set to `false` in production |

---

## Production Notes

- Set `SECRET_KEY` to a long random value via environment variable.
- Set `FLASK_DEBUG=false`.
- Serve with a production WSGI server: `pip install waitress` → `waitress-serve --port=8000 BACKEND.app:app`
- Place behind a reverse proxy (Nginx / Caddy) for HTTPS termination.
- The SQLite file at `BACKEND/database/banking.db` should be backed up regularly.

---

## Reference Documents

- [`IMPLEMENTATION_PLAN.md`](./IMPLEMENTATION_PLAN.md) — Architecture & planning
- [`STEP_BY_STEP_IMPLEMENTATION_GUIDE.md`](./STEP_BY_STEP_IMPLEMENTATION_GUIDE.md) — Developer implementation guide
