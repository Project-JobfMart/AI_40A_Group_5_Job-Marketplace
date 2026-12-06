# Jobmart Nepal - Sprint 1: User Story #1 (Registration) and User Story #6 (Change Password)

Only these two stories are implemented. Structure follows the ST4005CMD lessons
(app factory, blueprint + OOP routes, controllers, models, `Database` class on MySQL, manual CSRF).

## Backlog tasks -> files
| Task | Story #1 Registration | Story #6 Change Password |
|---|---|---|
| Backend (Database & API) | `app/database.py` (users table), `app/models/user.py`, `app/validation.py`, `AuthController.register` | `User.find_by_id` / `User.update_password`, `validate_password_change`, `AuthController.change_password`, `app/auth.py` (`login_required`) |
| Frontend design | `templates/register.html` | `templates/change_password.html` (+ shared `_form_macros.html`, `static/style.css`) |
| TDD | `tests/unit/test_validation.py`, `tests/integration/test_register_routes.py` | same unit file, `tests/integration/test_change_password_routes.py` |
| Frontend integration & state | `static/register.js`, per-field errors, form refill | `static/change_password.js`, per-field errors (shared `static/password_rules.js`) |
| BDD | `tests/bdd/features/registration.feature` | `tests/bdd/features/change_password.feature` |

## Run it
1. MySQL running, then once: `CREATE DATABASE flask_crud;`
2. Put your MySQL password in `config.py` (or set `MYSQL_PASSWORD` etc. as environment variables).
3. ```
   python -m venv venv
   venv\Scripts\activate             (Mac/Linux: source venv/bin/activate)
   pip install -r requirements.txt
   python run.py                     -> http://127.0.0.1:5000/  (redirects to /login; use Register)
   ```
4. Tests: `pip install -r requirements-dev.txt` then `python -m pytest` (82 tests).
   They use a separate `jobmart_test` database (created if missing). MySQL must be running.

## Behaviour
**Register** `POST /register`: validate -> scrypt-hash -> insert -> flash -> redirect to `/login`.
302 success, 422 invalid, 409 duplicate email, 403 bad CSRF. Roles: `candidate` or `employer` (employers need a company name); terms must be accepted.

**Change password** `GET/POST /change-password` (login required):
needs current password (checked against the stored hash), new password that follows the same rules as registration,
different from the current one, confirmed. Updates only the logged-in user (a user id sent in the form is ignored).
302 back to the page on success, 422 on errors, 403 bad CSRF, 302 to `/login` when logged out.

## Login
`GET/POST /login` checks the email, password, and selected account type against the `users` table. Successful login sets
`session["user_id"]` and the normalized role, then redirects to the role dashboard. The remember-me option makes the
session persistent. Invalid input returns 400, invalid credentials or account type returns 401, and POST requests require
CSRF protection.

Email verification is not currently enforced when signing in; verification records are not yet linked to user accounts.

## Not included on purpose
Logout, enforcing email verification at sign-in, forgot-password, social login, admin management, profile features, and
rate limiting.
Known gaps: no limit on wrong current-password attempts; changing the password does not sign out other devices.
Before deploying: change `SECRET_KEY` and the DB password, run with `debug=False`.

## Notes
- `style.css` follows the lesson, but the PDF cuts off the right edge of several lines, so those values were rebuilt.
  The block at the bottom ("Registration") is extra and used by both pages.
- `flask-wtf` is in `requirements.txt` as in Lesson 1 but unused: CSRF is the manual `before_request` version.
