# User Story 1–18 Code Map

This project copy implements the linked `JobMart-Updated` structure through Story 18 only. Story-specific routes, tests, and interface features for Stories 19–30 are intentionally excluded.

## Stories and primary code locations

| Story | Feature | Main implementation |
|---|---|---|
| 1 | Registration | `app/routes/auth_routes.py`, `app/controllers/auth_controller.py`, `app/validation.py`, `app/models/user_model.py`, `app/templates/auth/register.html` |
| 2 | Email verification | `app/routes/auth_routes.py`, `app/controllers/auth_controller.py`, `app/services/mailer.py`, `app/templates/auth/verify.html` |
| 3 | Login | `app/routes/auth_routes.py`, `app/controllers/auth_controller.py`, `app/templates/auth/login.html` |
| 4 | Password reset | `app/routes/auth_routes.py`, `app/controllers/auth_controller.py`, `app/models/user_model.py`, reset-password templates |
| 5 | Role-based access | `app/auth.py`, `app/controllers/auth_controller.py`, `app/__init__.py`, `app/templates/errors/403.html` |
| 6 | Change password | `app/routes/auth_routes.py`, `app/controllers/auth_controller.py`, `app/templates/auth/change_password.html` |
| 7 | Candidate profile | `app/routes/profile_routes.py`, `app/controllers/profile_controller.py`, `app/models/profile_model.py`, `app/templates/seeker/profile.html` |
| 8 | Skills management | `app/routes/profile_routes.py`, `app/controllers/profile_controller.py`, `app/models/profile_model.py`, seeker profile template |
| 9 | Company profile | `app/routes/profile_routes.py`, `app/controllers/profile_controller.py`, `app/models/profile_model.py`, `app/templates/employer/company.html` |
| 10 | Post a job | `app/routes/job_routes.py`, `app/controllers/job_controller.py`, `app/models/job_model.py`, `app/templates/employer/job_form.html` |
| 11 | Manage postings | `app/routes/job_routes.py`, `app/controllers/job_controller.py`, `app/models/job_model.py`, `app/templates/employer/dashboard.html` |
| 12 | Browse jobs | `app/routes/job_routes.py`, `app/controllers/job_controller.py`, `app/models/job_model.py`, `app/templates/jobs/list.html`, `app/templates/jobs/detail.html` |
| 13 | CV upload and privacy | `app/routes/profile_routes.py`, `app/controllers/profile_controller.py`, `app/models/profile_model.py`, `uploads/` |
| 14 | Job application | `app/routes/application_routes.py`, `app/controllers/application_controller.py`, `app/models/application_model.py`, `app/templates/jobs/detail.html` |
| 15 | View applicants | `app/routes/application_routes.py`, `app/controllers/application_controller.py`, `app/models/application_model.py`, `app/templates/employer/applicants.html` |
| 16 | Application status | `app/routes/application_routes.py`, `app/controllers/application_controller.py`, `app/models/application_model.py`, `app/templates/seeker/applications.html` |
| 17 | Keyword search | `app/controllers/job_controller.py`, `app/models/job_model.py`, `app/templates/jobs/list.html` |
| 18 | Combined filters | `app/controllers/job_controller.py`, `app/models/job_model.py`, `app/templates/jobs/list.html` |

## Tests and schema

- Integration tests for Stories 1–18: `tests/integration/test_routes_and_stories.py`
- Unit tests: `tests/unit/`
- BDD scenarios: `features/stories_01_06_auth.feature`, `features/stories_07_12_profiles_jobs.feature`, and `features/stories_13_18_applications_discovery.feature`
- MySQL schema: `schema.sql` and its synchronized copy at `app/database/schema.sql`
