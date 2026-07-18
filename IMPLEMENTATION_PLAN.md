# Banking Web Application — Implementation Plan

> **Document Type:** High-Level Planning & Architecture
> **Status:** Draft
> **Scope:** Frontend (HTML/Bootstrap) · Backend (Python Flask) · Database (SQLite)

---

## Table of Contents

1. [Solution Overview](#1-solution-overview)
2. [High-Level Architecture](#2-high-level-architecture)
3. [Component Design](#3-component-design)
4. [Folder Structure](#4-folder-structure)
5. [Module Breakdown](#5-module-breakdown)
6. [Implementation Roadmap](#6-implementation-roadmap)

---

## 1. Solution Overview

### 1.1 Objective

Deliver a lightweight, browser-based banking web application that allows registered customers to securely log in, view their account balance, and perform basic fund transactions (deposit and withdrawal) through a clean, responsive interface.

### 1.2 Scope

| In Scope | Out of Scope |
|---|---|
| Customer login and session management | Multi-factor authentication (MFA) |
| Personal dashboard with account summary | Admin / bank-staff portal |
| View account balance | Inter-bank transfers |
| Deposit funds | Loan or credit-card management |
| Withdraw funds | Mobile native application |
| Logout | Real payment gateway integration |

### 1.3 Users

| Role | Description |
|---|---|
| **Customer** | A pre-registered bank customer who can log in, view their balance, and perform transactions. |

### 1.4 Functional Requirements

| ID | Requirement |
|---|---|
| FR-01 | A customer must be able to log in with a username and password. |
| FR-02 | A customer must be redirected to a personal dashboard upon successful login. |
| FR-03 | The dashboard must display the customer's name and current account balance. |
| FR-04 | A customer must be able to deposit a positive monetary amount. |
| FR-05 | A customer must be able to withdraw a monetary amount not exceeding their current balance. |
| FR-06 | All transactions must be reflected immediately in the displayed balance. |
| FR-07 | A customer must be able to log out, terminating their session. |
| FR-08 | Unauthenticated users must be redirected to the login page. |

### 1.5 Non-Functional Requirements

| ID | Requirement |
|---|---|
| NFR-01 | **Security** — Passwords must be stored as hashed values; sessions must expire on logout. |
| NFR-02 | **Usability** — The UI must be responsive and render correctly on desktop and tablet viewports. |
| NFR-03 | **Performance** — Page loads and transaction responses must complete within 2 seconds under normal load. |
| NFR-04 | **Maintainability** — Frontend and Backend code must be separated into distinct folders with clear boundaries. |
| NFR-05 | **Portability** — The application must run in any standard Python 3.x environment with no external database server. |

### 1.6 Assumptions

- All customer accounts are pre-seeded in the database; self-registration is out of scope for this phase.
- SQLite is acceptable for single-instance deployment; no high-availability or concurrent write scaling is required.
- The application runs over HTTP on localhost during development; HTTPS configuration is an operational concern.
- Bootstrap CDN is acceptable for UI styling; no offline asset pipeline is required.
- A single currency (e.g., USD) is used throughout; no multi-currency support is needed.

---

## 2. High-Level Architecture

### 2.1 Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        CUSTOMER BROWSER                         │
│                                                                 │
│   ┌─────────────────────────────────────────────────────────┐   │
│   │              FRONTEND  (FRONTEND/)                      │   │
│   │                                                         │   │
│   │   HTML Templates   ◄──►   Bootstrap CSS/Components      │   │
│   │   (Login · Dashboard · Deposit · Withdraw)              │   │
│   └───────────────────────────┬─────────────────────────────┘   │
└───────────────────────────────│─────────────────────────────────┘
                                │  HTTP Requests (form POST / GET)
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                    BACKEND  (BACKEND/)                          │
│                                                                 │
│   ┌───────────────┐   ┌───────────────┐   ┌─────────────────┐  │
│   │  Auth Module  │   │  Account Mgmt │   │  Transaction    │  │
│   │  (login /     │   │  (balance /   │   │  Module         │  │
│   │   logout)     │   │   dashboard)  │   │  (deposit /     │  │
│   └───────┬───────┘   └───────┬───────┘   │   withdraw)     │  │
│           │                   │           └────────┬────────┘  │
│           └───────────────────┴────────────────────┘           │
│                               │                                 │
│                    Flask Route Dispatcher                       │
│                    Session Manager                              │
└───────────────────────────────┬─────────────────────────────────┘
                                │  SQL Queries (SQLite3 / ORM)
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                   DATABASE  (BACKEND/database/)                 │
│                                                                 │
│            SQLite File  ──►  customers · transactions           │
└─────────────────────────────────────────────────────────────────┘
```

### 2.2 Frontend → Backend → Database Interaction

| Layer | Technology | Role |
|---|---|---|
| **Frontend** | HTML + Bootstrap | Renders UI, collects user input, submits forms |
| **Backend** | Python Flask | Handles routing, business logic, session state, data access |
| **Database** | SQLite | Persists customer records and transaction history |

- The Frontend communicates with the Backend exclusively through standard HTML form submissions (GET/POST).
- The Backend validates inputs, applies business rules, queries or updates the Database, and returns a rendered HTML response.
- No JavaScript API calls (XHR/fetch) are required in the initial phase; the application follows the classic server-side rendering model.

### 2.3 Request Lifecycle

```
Customer Action (e.g., Submit Deposit Form)
        │
        ▼
Browser sends HTTP POST /deposit
        │
        ▼
Flask Router matches route → invokes deposit() view function
        │
        ├─► Session check — is user authenticated?
        │         └── No  →  Redirect to /login
        │
        ├─► Input validation (amount > 0, numeric)
        │         └── Fail → Re-render form with error message
        │
        ├─► Business logic — calculate new balance
        │
        ├─► Database write — update balance, record transaction
        │
        └─► Redirect to /dashboard (POST-Redirect-GET pattern)
                │
                ▼
        Flask renders dashboard.html with updated balance
                │
                ▼
        Browser displays updated Dashboard to Customer
```

---

## 3. Component Design

### 3.1 Frontend Responsibilities

| Responsibility | Detail |
|---|---|
| **Page Rendering** | Provide an HTML template for each application screen (login, dashboard, deposit, withdraw). |
| **Styling & Layout** | Use Bootstrap grid and components for a responsive, consistent appearance. |
| **Form Handling** | Collect and submit user input (credentials, transaction amounts) via standard HTML forms. |
| **User Feedback** | Display server-side flash messages (success / error) inline on the relevant page. |
| **Navigation** | Provide links between dashboard, transaction pages, and logout. |
| **Session Awareness** | Rely on the backend session cookie; no client-side authentication logic. |

### 3.2 Backend Responsibilities

| Responsibility | Detail |
|---|---|
| **Routing** | Define URL routes for each feature: `/login`, `/logout`, `/dashboard`, `/deposit`, `/withdraw`. |
| **Authentication** | Verify credentials against hashed passwords; create and destroy Flask session tokens. |
| **Session Guard** | Protect all non-login routes with a session check decorator; redirect unauthenticated requests. |
| **Business Logic** | Enforce rules: positive deposit amounts, withdrawal ≤ available balance. |
| **Data Access** | Abstract all database reads and writes through a dedicated data-access layer. |
| **Template Rendering** | Pass context variables (customer name, balance, messages) to Jinja2 templates. |
| **Error Handling** | Return meaningful feedback for invalid inputs and failed operations. |

### 3.3 Database Responsibilities

| Responsibility | Detail |
|---|---|
| **Customer Storage** | Persist customer identity and hashed credentials. |
| **Balance Tracking** | Maintain the current account balance per customer. |
| **Transaction Log** | Record every deposit and withdrawal with a timestamp for auditability. |
| **Data Integrity** | Enforce constraints (non-negative balance, required fields) at the storage level. |

---

## 4. Folder Structure

```
banking-app/
│
├── FRONTEND/                        # All browser-facing assets
│   ├── templates/                   # Jinja2 HTML templates (served by Flask)
│   │   ├── base.html                # Shared layout: navbar, Bootstrap, flash messages
│   │   ├── login.html               # Login form page
│   │   ├── dashboard.html           # Customer dashboard (balance summary)
│   │   ├── deposit.html             # Deposit funds form
│   │   └── withdraw.html            # Withdraw funds form
│   └── static/                      # Static assets served directly
│       ├── css/
│       │   └── custom.css           # Project-specific style overrides
│       └── img/
│           └── logo.png             # Bank branding assets
│
├── BACKEND/                         # All server-side Python code
│   ├── app.py                       # Flask application entry point; app factory
│   ├── config.py                    # Environment configuration (secret key, DB path)
│   ├── routes/                      # Route handlers grouped by feature
│   │   ├── auth.py                  # /login, /logout routes
│   │   ├── dashboard.py             # /dashboard route
│   │   └── transactions.py          # /deposit, /withdraw routes
│   ├── services/                    # Business logic layer
│   │   ├── auth_service.py          # Password hashing, credential verification
│   │   └── account_service.py       # Balance retrieval, deposit/withdraw logic
│   ├── data/                        # Data-access layer
│   │   └── db.py                    # SQLite connection helpers, query functions
│   └── database/                    # Database artefacts
│       └── banking.db               # SQLite database file (runtime-generated)
│
└── IMPLEMENTATION_PLAN.md           # This document
```

### Folder Responsibility Summary

| Folder / File | Purpose |
|---|---|
| `FRONTEND/templates/` | HTML pages rendered server-side by Flask/Jinja2 |
| `FRONTEND/static/` | CSS overrides and image assets delivered to the browser |
| `BACKEND/app.py` | Bootstraps and runs the Flask application |
| `BACKEND/config.py` | Centralises environment-specific settings |
| `BACKEND/routes/` | Maps URLs to view functions; keeps routing thin |
| `BACKEND/services/` | Contains all business rules; keeps routes free of logic |
| `BACKEND/data/` | Isolates all database interaction behind a single module |
| `BACKEND/database/` | Houses the SQLite file; separated for easy backup/reset |

---

## 5. Module Breakdown

### 5.1 Authentication Module

**Purpose:** Control access to the application through login and logout flows.

| Concern | Description |
|---|---|
| Login | Accept username and password, verify against stored hash, establish Flask session. |
| Session Management | Store authenticated customer ID in the server-side session; invalidate on logout. |
| Route Protection | A reusable decorator (or helper) checks session state before any protected route executes. |
| Logout | Clear the session and redirect the customer to the login page. |

**Key Interactions:** Reads customer credentials from the Database; writes session state to Flask session store.

---

### 5.2 Dashboard Module

**Purpose:** Provide the authenticated customer with a personalised summary view.

| Concern | Description |
|---|---|
| Greeting | Display the customer's full name retrieved from the session / database. |
| Balance Display | Fetch and display the current account balance in a formatted currency view. |
| Navigation | Provide clearly labelled actions: Deposit, Withdraw, Logout. |

**Key Interactions:** Reads customer record and current balance from the Database.

---

### 5.3 Account Management Module

**Purpose:** Manage customer account data and balance state.

| Concern | Description |
|---|---|
| Balance Retrieval | Query the current balance for the logged-in customer. |
| Balance Update | Apply an approved deposit or withdrawal delta to the stored balance atomically. |

**Key Interactions:** Acts as the intermediary between Transaction logic and the Database layer; called by the Transaction module.

---

### 5.4 Transactions Module

**Purpose:** Handle deposit and withdrawal business operations.

| Concern | Description |
|---|---|
| Deposit | Validate that the deposit amount is a positive number; delegate balance update to Account Management. |
| Withdrawal | Validate that the withdrawal amount is positive and does not exceed the current balance; delegate balance update. |
| Transaction Logging | Record each completed operation (type, amount, timestamp, customer) in the transaction log. |
| User Feedback | Return success or descriptive error messages to the UI via Flask flash messages. |

**Key Interactions:** Calls Account Management service for balance updates; writes transaction records to the Database.

---

## 6. Implementation Roadmap

### 6.1 Development Phases

| Phase | Name | Description | Estimated Effort |
|---|---|---|---|
| **Phase 1** | Project Setup | Initialise folder structure, install Flask, configure SQLite connection, create base HTML template with Bootstrap. | 0.5 day |
| **Phase 2** | Database Initialisation | Define and seed the SQLite database with sample customer data and initial balances. | 0.5 day |
| **Phase 3** | Authentication | Implement login/logout routes, password hashing, session creation, and route-protection decorator. | 1 day |
| **Phase 4** | Dashboard | Build the dashboard route and template displaying customer name and balance. | 0.5 day |
| **Phase 5** | Transactions | Implement deposit and withdrawal routes, input validation, balance update logic, and transaction logging. | 1 day |
| **Phase 6** | UI Polish | Apply Bootstrap styling, flash message display, responsive layout review, and navigation refinement. | 0.5 day |
| **Phase 7** | Testing & Verification | End-to-end manual testing of all user flows; fix defects; verify session security behaviour. | 1 day |

**Total Estimated Effort: ~5 development days**

### 6.2 Phase Dependencies

```
Phase 1 (Setup)
    │
    └──► Phase 2 (Database)
              │
              └──► Phase 3 (Authentication)
                        │
                        └──► Phase 4 (Dashboard)
                                  │
                                  └──► Phase 5 (Transactions)
                                            │
                                            └──► Phase 6 (UI Polish)
                                                      │
                                                      └──► Phase 7 (Testing)
```

### 6.3 Key Dependencies

| Dependency | Type | Required By |
|---|---|---|
| Python 3.x | Runtime | All backend phases |
| Flask | Python package | Phases 3–7 |
| Werkzeug (bundled with Flask) | Python package | Phase 3 (password hashing) |
| Bootstrap (CDN) | Frontend library | Phases 1, 6 |
| SQLite3 (Python stdlib) | Standard library | Phase 2 onwards |

---

*This document is intended for planning and review purposes only. It does not constitute a technical specification, API contract, or database schema.*
