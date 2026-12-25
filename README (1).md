# JobMart - FlaskApp-OOP

Built with the structure from the course: Routes -> Controllers -> Models -> Database.

## User stories included (all 12)

| # | Story | Where |
|---|-------|-------|
| 1 | Registration | `AuthController.register` |
| 2 | Email Verification | `AuthController.verify_email`, `resend_verification` |
| 3 | Login | `AuthController.login` |
| 4 | Reset Password | `AuthController.forgot_password`, `reset_password` |
| 5 | Role-Based Access | `app/auth.py` (`role_required`, `candidate_required`, `employer_required`, `admin_required`) |
| 6 | Change Password | `AuthController.change_password` |
| 7 | Candidate Profile | `CandidateController.profile` |
| 8 | Skills Management | `CandidateController.skills`, `add_skill`, `delete_skill` |
| 9 | Company Profile | `CompanyController.company` |
| 10 | Post a Job | `JobController.create_job` |
| 11 | Manage Postings | `JobController.my_jobs`, `edit_job`, `set_status`, `delete_job` |
| 12 | Browse Jobs | `JobController.browse_jobs`, `job_detail` |

## Run it

1. Start MySQL and create the database once:
   ```sql
   CREATE DATABASE flask_crud;
   ```
2. Set your MySQL connection details in `.env` (`DB_HOST`, `DB_PORT`,
   `DB_USER`, `DB_PASSWORD`, and `DB_NAME`). The app loads these settings on
   startup; the existing `MYSQL_*` environment variables are also supported.
3. Install, set up the database and run:
   ```
   python -m venv venv
   venv\Scripts\activate          (Windows)   |   source venv/bin/activate   (Mac/Linux)
   pip install -r requirements.txt
   flask --app run init-db        (safe to run again; adds missing columns, including job-report fields)
   flask --app run create-admin
   python run.py
   ```
4. Open http://127.0.0.1:5000/login

For debug mode set `FLASK_DEBUG=1`. For neural matching install
`requirements-semantic.txt` and set `ENABLE_TRANSFORMER=1`.

## Emails (stories #2 and #4)

Without SMTP settings nothing is emailed. The verification and reset links are
**printed in the terminal** where `python run.py` is running - copy the link into the browser.
To send real emails, set `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `MAIL_FROM`
(and `BASE_URL`) in `config.py` or as environment variables.

## Roles

- **Job Seeker** (`candidate`): profile, skills, browse jobs
- **Employer** (`employer`): company profile, post / manage jobs, browse jobs
- **Admin** (`admin`): seeded account; dashboard only (user management is not one of the 12 stories)
