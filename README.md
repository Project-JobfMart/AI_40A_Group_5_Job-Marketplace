# JobMart - Job Marketplace

JobMart is a Flask-based job marketplace project. It includes a landing page, account registration and email verification, login, password reset and change, role-specific dashboards, and skills management.

## Features and current status

- **Landing page:** served at `/`.
- **Login:** checks the submitted email, password, account type, and verified status against the `users` table.
- **Role-based access:** supports job seeker, employer, and administrator roles. The dashboard routes are `/job-seeker/dashboard`, `/employer/dashboard`, and `/administrator/dashboard`.
- **Email verification:** registration creates an unverified account and emails a one-time code. Login is blocked until the code is confirmed. Codes are hashed and persisted with an expiry, resend delay, and attempt limit.
- **Password reset:** `/reset-password` emails a one-time code to a verified account and accepts a new password after confirmation.
- **Registration:** `/register` validates and creates job-seeker and employer accounts; administrator accounts are not self-registered.
- **Password change:** signed-in users must provide their current password at `/change-password`.
- **Skills management:** job seekers can add, edit, and remove up to 30 personal skills at `/job-seeker/skills`.

The authentication flows require SMTP configuration outside debug mode. In local debug mode, codes are written to the application log for development.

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

Database connection settings (`MYSQL_HOST`, `MYSQL_USER`, `MYSQL_PASSWORD`, and `MYSQL_DATABASE`) are currently set in [`config.py`](config.py). Update them for your local MySQL installation. When the application starts, it creates the required authentication tables and adds the verification column to an existing `users` table if needed. Existing accounts are kept verified during this upgrade.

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

Email verification and password reset use SMTP with STARTTLS. Configure these environment variables to send mail:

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

Authentication and registration tests exercise the real app with temporary SQLite databases. Role-access tests also cover the real role-specific dashboard routes.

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
- Configure SMTP and a strong `SECRET_KEY` before deploying; do not rely on debug-mode code logging in production.
- One-time email codes are persisted in the application database, expire after 10 minutes, and are limited to five verification attempts.
