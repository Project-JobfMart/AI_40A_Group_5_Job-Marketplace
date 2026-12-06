# JobMart - Job Marketplace

JobMart is a Flask-based job marketplace project. It includes a landing page, a MySQL-backed login flow, role-specific dashboards, and an email-verification prototype. The codebase also contains registration and password-change UI/controller work that is not yet fully connected to routes.

## Features and current status

- **Landing page:** served at `/`.
- **Login:** checks the submitted email, password, and account type against the `users` table.
- **Role-based access:** supports job seeker, employer, and administrator roles. The dashboard routes are `/job-seeker/dashboard`, `/employer/dashboard`, and `/administrator/dashboard`.
- **Email verification prototype:** provides verification pages and SMTP delivery code. Verification records are kept in process memory, are lost when the app restarts, and are not linked to user accounts. The verification POST flow still needs integration with the app-wide CSRF middleware.
- **Registration prototype:** `/register` currently serves a client-side mock form. It does not submit account details to the backend. A registration controller and validation helpers exist, but are not wired into this route.
- **Password change:** controller and template code exist, but there is currently no registered password-change route.

These authentication-related flows are still under development. In particular, email verification is not required for login.

## Requirements

- Python 3.9 or newer
- MySQL Server
- Packages listed in [`requirements.txt`](requirements.txt)

## Setup

### 1. Create and activate a virtual environment

On Windows PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

On macOS or Linux:

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
```

### 2. Configure MySQL

Create the database before starting the application. The default database name is `flask_crud`:

```sql
CREATE DATABASE flask_crud CHARACTER SET utf8mb4;
```

Database connection settings (`MYSQL_HOST`, `MYSQL_USER`, `MYSQL_PASSWORD`, and `MYSQL_DATABASE`) are currently set in [`config.py`](config.py). Update them for your local MySQL installation. When the application starts, it creates the `users` table if it does not already exist. There are no database migrations.

### 3. Set a Flask secret key

The default secret key in `config.py` is only suitable for local development. Set a private value in your environment before running the app.

PowerShell:

```powershell
$env:SECRET_KEY = "replace-with-a-long-random-value"
```

macOS or Linux:

```bash
export SECRET_KEY="replace-with-a-long-random-value"
```

### 4. Start the development server

```bash
python run.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000). `run.py` enables Flask debug mode; do not use this development server or debug mode in production.

## Email configuration

Email verification uses SMTP with STARTTLS. Configure these environment variables to send mail:

| Variable | Purpose | Default |
| --- | --- | --- |
| `MAIL_SERVER` | SMTP server hostname | Unset |
| `MAIL_PORT` | SMTP server port | `587` |
| `MAIL_USERNAME` | SMTP account and sender address | Unset |
| `MAIL_PASSWORD` | SMTP account password | Unset |

Without a mail server configured, verification email delivery is unavailable outside debug mode. In debug mode, the generated code is written to the application log for development.

## Tests

Install pytest in the active virtual environment if it is not already installed:

```bash
python -m pip install pytest
python -m pytest -q
```

The current role-access tests use a small stand-in Flask app and do not require a MySQL database. They cover role constants, access control, redirects, API-style authorization responses, and role-specific dashboard content; they are not integration tests for the real app.

## Project layout

```text
app/
  auth.py                 Login and role-access helpers
  database.py             MySQL connection and table initialization
  validation.py           Registration and password validation
  controllers/            Authentication and verification logic
  models/                 User model and shared model helpers
  routes/                 Flask blueprints and error handlers
  static/                 CSS, JavaScript, and images
  templates/              Jinja templates
config.py                 Application and database configuration
run.py                    Development entry point
tests/                    Pytest tests
```

## Security and deployment notes

- Replace the default `SECRET_KEY` and protect all database and SMTP credentials.
- Keep Flask debug mode disabled in any deployed environment; use a production WSGI server.
- Verification state is process-local, so it is not suitable for multi-worker or production use.
- Registration currently does not create accounts, and email verification is not integrated with the login flow.
