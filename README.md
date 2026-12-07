# Jobmart Nepal - Sprint 1: User Story #1 (Registration) and User Story #6 (Change Password)

Registration and Change Password are implemented, with a basic login flow so users can access protected pages.
Structure follows the ST4005CMD lessons (app factory, blueprints, controllers, models, manual CSRF).

## Backlog tasks -> files
| Task | Story #1 Registration | Story #6 Change Password |
|---|---|---|
| Backend (Database & API) | `app/database.py` (users table), `app/models/user.py`, `app/validation.py`, `AuthController.register` | `User.find_by_id` / `User.update_password`, `validate_password_change`, `AuthController.change_password`, `app/auth.py` (`login_required`) |
| Frontend design | `templates/register.html` | `templates/change_password.html` (+ shared `_form_macros.html`, `static/style.css`) |
| TDD | `tests/unit/test_validation.py`, `tests/integration/test_register_routes.py` | same unit file, `tests/integration/test_change_password_routes.py` |
| Frontend integration & state | `static/register.js`, per-field errors, form refill | `static/change_password.js`, per-field errors (shared `static/password_rules.js`) |
| BDD | `tests/bdd/features/registration.feature` | `tests/bdd/features/change_password.feature` |

## Run it
1. The app uses local SQLite at `jobmart.db` by default (override with `SQLITE_DATABASE`).
   To use MySQL, set `DATABASE_BACKEND=mysql`, start MySQL, create `flask_crud`, and configure database credentials.
2. ```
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

## Not included on purpose
Logout, email verification, admin features, dashboard/profile, rate limiting.
Known gaps: no limit on wrong current-password attempts; changing the password does not sign out other devices.
Before deploying: change `SECRET_KEY` and the DB password, run with `debug=False`.

## Skills management
Job seekers can add, edit, and remove up to 30 skills at `/job-seeker/skills`.
The skills page is available after signing in and is linked from the job-seeker menu.
Run the app with `python run.py`; run the skills and registration flow tests with
`python -m pytest tests/test_skills.py tests/test_auth_flow.py`.

## Notes
- `style.css` follows the lesson, but the PDF cuts off the right edge of several lines, so those values were rebuilt.
  The block at the bottom ("Registration") is extra and used by both pages.
- `flask-wtf` is in `requirements.txt` as in Lesson 1 but unused: CSRF is the manual `before_request` version.
