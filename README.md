# Jobmart Nepal — *Your Career. Our Priority.* (`JobMart-Updated/`)

Explainable two-way job and candidate matching platform built with **Python Flask (OOP Blueprints + MVC)** and **MySQL (`PyMySQL`, database `flask_crud`)** for **ST4005CMD Integrative Project (AI 40A Group 5)**.

This separate **`JobMart-Updated/`** folder is a clean, unified rebuild combining the team's GitHub repository (`AI_40A_Group_5_Job-Marketplace`) with all **30 user stories**, **5 engineering layers per story**, and the **Clean Modern SaaS UI** — while keeping the original `FlaskApp-OOP/` backup completely untouched.

---

## Project Architecture (`JobMart-Updated/`)

- `run.py` — Flask entry point (`create_app()`).
- `config.py` — Environment config supporting both `DB_*` and legacy `MYSQL_*` variables (no hardcoded passwords) plus 5-dimension weights (`skills: 40`, `experience: 20`, `education: 15`, `location: 15`, `preferences: 10`).
- `schema.sql` & `app/database/schema.sql` — Unified MySQL 8 / InnoDB DDL across all 13 relational tables.
- `app/__init__.py` — Application factory (`create_app()`), `before_request` CSRF protection, session user loader, `register_routes(app)`, CLI commands (`init-db`, `create-admin`).
- `app/database.py` — Clean parameterized `PyMySQL` `Database` wrapper with `DictCursor` and `transaction()`.
- `app/auth.py` & `app/validation.py` — Preserved GitHub role normalization (`candidate`/`job_seeker` -> `seeker`, `administrator` -> `admin`), RBAC decorators (`login_required`, `role_required`, `seeker_required`, `employer_required`, `admin_required`), and pure-Python validation rules.
- `app/services/mailer.py` — OOP `Mailer` service (SMTP dispatch with dev console link fallback).
- `app/models/` — Inheriting from `base_model.py` (`BaseModel`) with SQL-identifier safety (`AdminModel`, `ApplicationModel`, `JobModel`, `MatchingModel`, `ProfileModel`, `UserModel`).
- `app/controllers/` — Inheriting from `base_controller.py` (`BaseController`) (`AdminController`, `ApplicationController`, `AuthController`, `JobController`, `MatchingController`, `ProfileController`).
- `app/routes/` — `register_routes(app)` registering 6 OOP Blueprint routers (`AuthRouter`, `ProfileRouter`, `JobRouter`, `ApplicationRouter`, `MatchingRouter`, `AdminRouter`).
- `app/matching/` — Decoupled explainable AI matching engine (`rules.py`, `semantic.py`, `taxonomy.py`, `explain.py`, `evaluate.py`).
- `app/templates/`, `app/static/css/tokens.css`, `app/static/css/styles.css`, `app/static/js/app.js` — Clean Modern SaaS UI (375px+, light & dark mode, WCAG AA tokens, reusable components, circular SVG match breakdown rings, async CSRF handlers).
- `tests/` & `features/` — Consolidated `unittest`/`pytest` unit & integration suites and `behave` BDD scenarios covering Stories 1–30.

### Full File Structure (`JobMart-Updated/`)

```text
JobMart-Updated/
├── .env.example
├── .gitignore
├── CODE_MAP_AND_STORY_GUIDE.md
├── README.md
├── config.py
├── requirements.txt
├── run.py
├── schema.sql
├── app/
│   ├── __init__.py
│   ├── auth.py
│   ├── database.py
│   ├── validation.py
│   ├── controllers/
│   │   ├── __init__.py
│   │   ├── admin_controller.py
│   │   ├── application_controller.py
│   │   ├── auth_controller.py
│   │   ├── base_controller.py
│   │   ├── job_controller.py
│   │   ├── matching_controller.py
│   │   └── profile_controller.py
│   ├── database/
│   │   └── schema.sql
│   ├── matching/
│   │   ├── __init__.py
│   │   ├── evaluate.py
│   │   ├── explain.py
│   │   ├── rules.py
│   │   ├── semantic.py
│   │   └── taxonomy.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── admin_model.py
│   │   ├── application_model.py
│   │   ├── base_model.py
│   │   ├── job_model.py
│   │   ├── matching_model.py
│   │   ├── profile_model.py
│   │   └── user_model.py
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── admin_routes.py
│   │   ├── application_routes.py
│   │   ├── auth_routes.py
│   │   ├── job_routes.py
│   │   ├── matching_routes.py
│   │   └── profile_routes.py
│   ├── services/
│   │   ├── __init__.py
│   │   └── mailer.py
│   ├── static/
│   │   ├── css/
│   │   │   ├── styles.css
│   │   │   └── tokens.css
│   │   └── js/
│   │       └── app.js
│   └── templates/
│       ├── base.html
│       ├── landing.html
│       ├── admin/
│       │   ├── evaluation.html
│       │   ├── moderation_logs.html
│       │   └── users.html
│       ├── auth/
│       │   ├── change_password.html
│       │   ├── forgot_password.html
│       │   ├── login.html
│       │   ├── register.html
│       │   ├── reset_password.html
│       │   └── verify.html
│       ├── employer/
│       │   ├── applicants.html
│       │   ├── company.html
│       │   ├── dashboard.html
│       │   └── job_form.html
│       ├── errors/
│       │   ├── 403.html
│       │   ├── 404.html
│       │   └── 500.html
│       ├── jobs/
│       │   ├── detail.html
│       │   └── list.html
│       ├── macros/
│       │   └── ui.html
│       └── seeker/
│           ├── applications.html
│           ├── notifications.html
│           ├── profile.html
│           ├── saved.html
│           └── skills_guidance.html
├── features/
│   ├── environment.py
│   ├── stories_01_06_auth.feature
│   ├── stories_07_12_profiles_jobs.feature
│   ├── stories_13_20_applications_discovery.feature
│   ├── stories_21_25_matching.feature
│   ├── stories_26_30_employer_admin.feature
│   └── steps/
│       └── jobmart_steps.py
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── integration/
│   │   └── test_routes_and_stories.py
│   └── unit/
│       ├── test_core_rules_and_validation.py
│       ├── test_github_validation_and_models.py
│       └── test_matching.py
└── uploads/
    └── .gitkeep
```

---

## GitHub Cleanup Guide (What to Remove vs. What to Keep)

The original GitHub repo (`AI_40A_Group_5_Job-Marketplace`) accumulated duplicate teammate merges and syntax issues (`app/database.py` trailing parenthesis, `app/routes/__init__.py` broken loop, missing `app/__init__.py`). In **`JobMart-Updated/`**, only the clean files above are kept. When cleaning your local/GitHub copy, **remove** these redundant items:

| Remove from old GitHub repo | Why it is unwanted | Clean replacement in `JobMart-Updated/` |
|---|---|---|
| `README (1).md` | Duplicate renamed README | `README.md` |
| `app/application_rules.py`, `app/applications_feature.py`, `app/job_filters.py` | Root-level loose feature scripts with in-memory `JOBS` mock list | `app/validation.py` + `app/models/job_model.py` + `app/models/application_model.py` |
| `app/controllers/application.py`, `applicationcontrollers.py`, `applicant_controller.py`, `cv_controller.py`, `search_controller.py`, `candidate_controller.py`, `company_controller.py` | Duplicate/overlapping feature controllers | Consolidated into `profile_controller.py`, `job_controller.py`, `application_controller.py` (inheriting `base_controller.py`) |
| `app/routes/auth/`, `applicant_routes.py`, `candidate_profile.py`, `candidate_routes.py`, `company.py`, `company_profile.py`, `company_routes.py`, `cv_routes.py`, `dashboard.py`, `filter_routes.py`, `search_routes.py` | Duplicate route aliases and unmounted blueprints | 6 clean OOP Blueprint routers registered via `app/routes/__init__.py` |
| `app/models/candidate_profile.py`, `candidate_skill.py`, `company_profile.py`, `cv_model.py`, `search_model.py`, `application.py`, `job.py`, `user.py` | Fragmented models without matching/admin support | Unified under `app/models/` inheriting `base_model.py` |
| `app/database/cv_schema.sql`, `app/database/search_indexes.sql` | Partial SQL fragments | Unified `schema.sql` & `app/database/schema.sql` |
| `app/static/auth/`, `landing/`, `seeker/`, `company/`, `applications/`, `application_status/`, `css/cv.css`, `css/search.css`, `js/application.js`, `js/cv_upload.js`, `js/search.js`, `style.css` | 15+ conflicting per-page CSS/JS files | Single SaaS system: `css/tokens.css`, `css/styles.css`, `js/app.js` |
| `app/templates/register.html`, `upload.html`, `upload-cv.html`, `cv/`, `search/`, `applications/`, `application_status/`, `auth/resend_verify.html`, `auth/verification_*.html`, `browse_jobs.html`, `dashboard.html`, `jobs_filter.html`, `my_jobs.html`, `skills.html`, `job_detail.html`, `job_form.html` | Duplicate/orphaned teammate HTML templates | Single organized `app/templates/{admin,auth,employer,errors,jobs,macros,seeker}/` hierarchy |
| `app/tests/`, `app/features/`, `app/pytest.ini`, `tests/applications/`, `tests/bdd/`, `tests/test_*.py` | Split duplicate test & BDD directories | Single `tests/{unit,integration}/` + single `features/` |

---

## Quick Start (Fresh Clone)

### 1. Create virtual environment & install dependencies

```bash
cd JobMart-Updated
python -m venv venv
# Windows: venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment & MySQL database (`flask_crud`)

```bash
cp .env.example .env
# Edit .env with your SECRET_KEY and MySQL DB_USER / DB_PASSWORD
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS flask_crud CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
mysql -u root -p flask_crud < schema.sql
```

### 3. Create an Administrator account & run the app

```bash
flask --app run create-admin
python run.py
```

Open `http://127.0.0.1:5000` in your browser.

---

## Importing Team Data (No Fabricated Metrics)

Log in as Admin and open **Admin → Evaluation & Taxonomy (`/admin/evaluation`)**:

1. **ESCO / O*NET Taxonomy CSV** columns:
   ```csv
   source_skill,target_skill,relation_type,similarity_weight,source_standard
   Flask,Django,same_framework_family,0.75,ESCO
   PostgreSQL,MySQL,relational_sql_sibling,0.80,ONET
   ```
2. **Team Hand-Labelled Evaluation Pairs CSV (200+ pairs)** columns:
   ```csv
   job_id,candidate_user_id,relevance_label,notes,labeled_by
   1,4,2,Exact Python & Flask match,Aakash
   1,5,1,Partial match via Django,Rachana
   ```
   `relevance_label` accepts `0` (not relevant), `1` (partial fit), or `2` (strong fit). The ablation table compares `rules`, `semantic`, and `hybrid` modes using `Precision@3/5/10` and `NDCG@3/5/10` computed strictly from your imported pairs.

---

## Running Automated Tests

```bash
# Unit tests (also works with python -m unittest discover -s tests/unit -v)
pytest tests/unit -v

# Full end-to-end integration tests across Stories 1-30
pytest tests/integration -v

# Behave BDD scenarios across all 30 stories
behave
```

---

## 30-Story × 5-Layer Traceability Matrix

Every user story (`1`–`30`) includes all 5 engineering layers: **Backend (DB & API)**, **Frontend (Design)**, **Frontend (API Integration & State)**, **TDD Testing**, and **BDD Testing**.

| # | Story | Backend (DB & API) | Frontend (Design: HTML + CSS) | Frontend (API Integration & State: JS) | TDD Tests | BDD Scenario |
|---|---|---|---|---|---|---|
| 1 | Registration | `users`, `/register`, `/api/auth/register` | `auth/register.html` + `styles.css` | `app.js` password toggle & loading lock + CSRF | `test_story_01_registration_and_duplicate_rejection` | `@story_01` |
| 2 | Email Verification | `tokens`, `/verify/<t>`, `/api/auth/verify/<t>` | `auth/verify.html` + `styles.css` toasts | `app.js` `showToast()` & dismiss handler | `test_story_02_email_verification_single_use` | `@story_02` |
| 3 | Login | Session cookie, `/login`, `/api/auth/login`, `/api/auth/session` | `auth/login.html` + `styles.css` | `app.js` password reveal, toast & loading lock | `test_story_03_login_generic_errors_and_session` | `@story_03` |
| 4 | Reset Password | `tokens (reset)`, `/forgot-password`, `/reset-password/<t>`, `/api/auth/*` | `auth/forgot_password.html`, `reset_password.html` + `styles.css` | `app.js` password reveal & submit loading state | `test_story_04_forgot_and_reset_password` | `@story_04` |
| 5 | Role-Based Access | `role_required()`, `/api/auth/session` | `errors/403.html`, `macros/ui.html` + `styles.css` nav | `app.js` active role nav & drawer state | `test_story_05_role_based_access_control` | `@story_05` |
| 6 | Change Password | `PasswordHasher`, `/change-password`, `/api/auth/change-password` | `auth/change_password.html` + `styles.css` | `app.js` password reveal & validation lock | `test_story_06_change_password_verifies_old` | `@story_06` |
| 7 | Candidate Profile | `candidate_profiles`, `/seeker/profile`, `/api/seeker/profile` | `seeker/profile.html` + `styles.css` workspace | `app.js` `data-api-profile-form` (`fetch` + toast) | `test_story_07_candidate_profile_create_and_edit` | `@story_07` |
| 8 | Skills Management | `skills`, `candidate_skills`, `/api/seeker/skills` (`GET/POST/DELETE`) | `seeker/profile.html` + `styles.css` `.skill-chip` | `app.js` `renderSkillChips()` live add/remove DOM | `test_story_08_skills_deduplicated_add_and_remove` | `@story_08` |
| 9 | Company Profile | `companies`, `/employer/company`, `/api/employer/company` | `employer/company.html` + `styles.css` cards | `app.js` `data-api-company-form` (`fetch` + toast) | `test_story_09_company_profile_create_and_edit` | `@story_09` |
| 10 | Post a Job | `jobs`, `job_skills`, `/employer/jobs/new`, `/api/employer/jobs` | `employer/job_form.html` + `styles.css` form grid | `app.js` client validation & loading lock | `test_story_10_post_job_validation_and_publish` | `@story_10` |
| 11 | Manage Postings | Ownership check, `/api/employer/jobs/<id>` (`PUT/DELETE/PATCH`) | `employer/dashboard.html` + `styles.css` tables/modal | `app.js` `data-api-job-status` + Escape confirm modal | `test_story_11_manage_job_edit_close_delete` | `@story_11` |
| 12 | Browse Jobs | `jobs` query, `/jobs`, `/jobs/<id>`, `/api/jobs`, `/api/jobs/<id>` | `jobs/list.html`, `jobs/detail.html` + `styles.css` | `app.js` match ring breakdown toggle | `test_story_12_browse_open_jobs_and_detail` | `@story_12` |
| 13 | CV Upload | `UPLOAD_FOLDER`, `/seeker/cv`, `/cv/<id>`, `/api/seeker/cv` | `seeker/profile.html` + `styles.css` toast/form | `app.js` CV file type/size check + private link | `test_story_13_cv_upload_validation_and_privacy` | `@story_13` |
| 14 | Job Application | `applications` (`UNIQUE`), `/jobs/<id>/apply`, `/api/jobs/<id>/apply` | `jobs/detail.html` + `styles.css` CTA/toast | `app.js` `data-api-apply-form` live applied card | `test_story_14_single_application_per_job` | `@story_14` |
| 15 | View Applicants | Ownership join, `/employer/jobs/<id>/applicants`, `/api/employer/jobs/<id>/applicants` | `employer/applicants.html` + `styles.css` workspace | `app.js` expandable applicant breakdown & CV link | `test_story_15_employer_sees_only_own_applicants` | `@story_15` |
| 16 | Application Status | Status workflow, `/api/employer/applications/<id>/status`, `/api/seeker/applications` | `seeker/applications.html`, `applicants.html` + `styles.css` timeline | `app.js` `data-api-app-status` live badge + timeline | `test_story_16_application_status_and_timeline` | `@story_16` |
| 17 | Keyword Search | `LIKE` title/company/skills, `/jobs?q=`, `/api/jobs?q=` | `landing.html`, `jobs/list.html` + `styles.css` hero | `app.js` filter state & auto-submit helper | `test_story_17_keyword_search_title_skill_company` | `@story_17` |
| 18 | Filters | `location`, `type`, `max_exp` SQL composition, `/api/jobs` | `jobs/list.html` + `styles.css` filter grid | `app.js` combined multi-filter state handler | `test_story_18_combined_filters` | `@story_18` |
| 19 | Sort & Pagination | `LIMIT/OFFSET` + `sort`, `/jobs?sort=&page=`, `/api/jobs` | `jobs/list.html` + `styles.css` `.pagination` | `app.js` sort auto-submit & URL-preserving paging | `test_story_19_sort_and_pagination_preserve_filters` | `@story_19` |
| 20 | Save Jobs | `saved_jobs`, `/jobs/<id>/save`, `/api/jobs/<id>/save`, `/api/seeker/saved` | `seeker/saved.html`, `jobs/detail.html` + `styles.css` | `app.js` `[data-async-save]` toggle button + toast | `test_story_20_save_list_unsave_jobs` | `@story_20` |
| 21 | Rule-Based Match | `match_scores`, `rules.py`, `/api/match/<id>?mode=rules` | `macros/ui.html` SVG ring + `styles.css` `.match-ring-svg` | `app.js` expandable `[data-match-toggle]` panel | `test_story_21_rule_based_5_dimension_score` + `test_matching.py` | `@story_21` |
| 22 | Notifications | `notifications`, `/api/notifications`, `/api/notifications/*/read` | `base.html` badge, `notifications.html` + `styles.css` | `app.js` live `#header-unread-badge` + mark-read DOM | `test_story_22_notifications_and_mark_read` | `@story_22` |
| 23 | Semantic Matching | `semantic.py` (`all-MiniLM-L6-v2`) + `taxonomy.py` (ESCO/O*NET) | `jobs/detail.html` + `styles.css` `.match-breakdown` | `app.js` mode toggle & partial credit breakdown | `test_story_23_semantic_and_taxonomy_partial_credit` + unit tests | `@story_23` |
| 24 | Match Explanation | `explain.py`, `explanation_json`, `/api/match/<id>` | `macros/ui.html` + `styles.css` `.dim-bar-list` | `app.js` toggleable 5-bar & reason chips | `test_story_24_match_explanation_matched_partial_missing` | `@story_24` |
| 25 | Skill Guidance | `explain.suggest_missing_skills`, `/seeker/guidance`, `/api/seeker/guidance` | `seeker/skills_guidance.html` + `styles.css` table | `app.js` `data-api-quick-skill` one-click add | `test_story_25_skill_guidance_missing_skills` | `@story_25` |
| 26 | Employer Dashboard | Aggregated SQL counts, `/employer/dashboard`, `/api/employer/dashboard` | `employer/dashboard.html` + `styles.css` `.stat-card` | `app.js` live job status updates without reload | `test_story_26_employer_dashboard_counts` | `@story_26` |
| 27 | Applicant Ranking | Dynamic scoring + sort desc, `/api/employer/jobs/<id>/rank` | `employer/applicants.html` + `styles.css` `.match-widget` | `app.js` expandable candidate match breakdown | `test_story_27_applicant_ranking_by_score` | `@story_27` |
| 28 | Matching Evaluation | `evaluation_pairs`, `evaluate.py`, `/api/admin/evaluation/*` | `admin/evaluation.html` + `styles.css` `.data-table` | `app.js` CSV validation + waiting-for-data state | `test_story_28_evaluation_csv_precision_ndcg_ablation` + unit tests | `@story_28` |
| 29 | User Management | `users` search/toggle, `/api/admin/users`, `/api/admin/users/<id>/toggle` | `admin/users.html` + `styles.css` `.data-table` | `app.js` `data-api-user-toggle` instant badge swap | `test_story_29_admin_user_search_and_deactivate` | `@story_29` |
| 30 | Moderation & Logs | `audit_logs`, `/api/admin/moderation`, `/api/admin/jobs/<id>/moderate` | `admin/moderation_logs.html` + `styles.css` `.data-table` | `app.js` `data-api-job-moderate` live badge & toast | `test_story_30_admin_moderation_and_audit_logs` | `@story_30` |

