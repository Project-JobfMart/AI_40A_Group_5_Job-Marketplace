# JobMart-Updated — Complete File Placement, Cleanup & 30-Story Code Map

This dedicated guide inside `JobMart-Updated/` shows:
1. **Where every file belongs** across the clean OOP Flask architecture.
2. **Which old GitHub folders/files to remove** vs. keep clean.
3. **Exact code locations (file paths + verified line numbers)** for all **30 User Stories** across all **5 engineering layers**:
   - Backend development (Database & API)
   - Frontend development (Design: HTML + CSS)
   - TDD Testing
   - Frontend Development (API integration & state: JS)
   - BDD Testing

> Your original `FlaskApp-OOP/` backup folder remains completely untouched.

---

## Part 1: Full Folder & File Placement (`JobMart-Updated/`)

| File Path | Role / What Goes Here |
|---|---|
| `.env.example` | Environment variable template (`SECRET_KEY`, `DB_*`/`MYSQL_*`, `MAIL_*`, `UPLOAD_*`) |
| `.gitignore` | Excludes `.env`, `venv/`, `__pycache__/`, and uploaded private CVs |
| `app/__init__.py` | Application factory (`create_app()`), CSRF `before_request`, user loader, `register_routes(app)`, CLI commands |
| `app/auth.py` | GitHub-preserved role normalization (`candidate`/`job_seeker` -> `seeker`) & RBAC decorators |
| `app/controllers/__init__.py` | Exports `BaseController` and all 6 domain controllers |
| `app/controllers/admin_controller.py` | Admin user management, job moderation & audit logs (Stories 29–30) |
| `app/controllers/application_controller.py` | Job application, status workflow, applicant viewer & notifications (Stories 14–16, 22) |
| `app/controllers/auth_controller.py` | Auth, registration, email verification, password reset & RBAC logic (Stories 1–6) |
| `app/controllers/base_controller.py` | OOP parent controller (`get_form_data()`, `is_logged_in()`, `flash_and_redirect()`, `json_error()`) |
| `app/controllers/job_controller.py` | Job creation, management, search/filters/pagination, saved jobs & employer stats (Stories 10–12, 17–20, 26) |
| `app/controllers/matching_controller.py` | Rule/semantic/hybrid match scoring, explanations, ranking, skill guidance & evaluation (Stories 21, 23–25, 27–28) |
| `app/controllers/profile_controller.py` | Seeker profile, deduplicated skills, company profile & private CV logic (Stories 7–9, 13) |
| `app/database/schema.sql` | Synchronized copy of unified DDL inside `app/database/` |
| `app/database.py` | Parameterized `PyMySQL` `Database` wrapper with `DictCursor` and `transaction()` |
| `app/matching/__init__.py` | Exports matching engine functions |
| `app/matching/evaluate.py` | Team evaluation pairs CSV importer, `Precision@K`, `NDCG@K`, and ablation runner |
| `app/matching/explain.py` | Unified `evaluate_match()` explanations (`matched`/`partial`/`missing`) & `suggest_skill_guidance()` |
| `app/matching/rules.py` | Level 1 rule-based scorer across 5 weighted dimensions (40/20/15/15/10 = 100) |
| `app/matching/semantic.py` | Level 2 `all-MiniLM-L6-v2` semantic similarity + offline lexical fallback |
| `app/matching/taxonomy.py` | Level 3 ESCO / O*NET CSV importer & graph similarity lookup |
| `app/models/__init__.py` | Exports `BaseModel` and all 6 domain models |
| `app/models/admin_model.py` | Admin user queries, job moderation & `audit_logs` (`AdminModel(BaseModel)`) |
| `app/models/application_model.py` | Applications, status updates & notifications (`ApplicationModel(BaseModel)`) |
| `app/models/base_model.py` | OOP parent model with SQL identifier safety (`find_all()`, `find_by_id()`, `count_all()`, `delete_by_id()`) |
| `app/models/job_model.py` | Jobs, `job_skills`, multi-filter search, pagination & `saved_jobs` (`JobModel(BaseModel)`) |
| `app/models/matching_model.py` | Cached `match_scores`, `taxonomy_relations` & `evaluation_pairs` (`MatchingModel(BaseModel)`) |
| `app/models/profile_model.py` | Candidate profiles, skills, CV path & companies SQL queries (`ProfileModel(BaseModel)`) |
| `app/models/user_model.py` | Users & verification/reset tokens SQL queries (`UserModel(BaseModel)`) |
| `app/routes/__init__.py` | `register_routes(app)` cleanly registering all 6 OOP Blueprint routers |
| `app/routes/admin_routes.py` | `AdminRouter` user search/toggle & moderation/audit log endpoints |
| `app/routes/application_routes.py` | `ApplicationRouter` apply, applicant list, status updates & notification endpoints |
| `app/routes/auth_routes.py` | `AuthRouter` web & `/api/auth/*` endpoints |
| `app/routes/job_routes.py` | `JobRouter` job discovery, saved jobs, employer dashboard & CRUD endpoints |
| `app/routes/matching_routes.py` | `MatchingRouter` match scoring, guidance, ranking & evaluation endpoints |
| `app/routes/profile_routes.py` | `ProfileRouter` seeker/employer profile, skills & private CV endpoints |
| `app/services/__init__.py` | Service package exports (`Mailer`) |
| `app/services/mailer.py` | SMTP email sender with development console link fallback |
| `app/static/css/styles.css` | Clean Modern SaaS component library (buttons, forms, cards, tables, modals, drawers, skeletons, badges) |
| `app/static/css/tokens.css` | Design tokens: 10-step neutrals, Deep Cobalt brand, Warm Amber accent, WCAG AA light/dark modes |
| `app/static/js/app.js` | Client-side validation, theme toggle, modals/drawers, sortable tables & async CSRF API handlers |
| `app/templates/admin/evaluation.html` | Jinja2 HTML view template extending `base.html` |
| `app/templates/admin/moderation_logs.html` | Jinja2 HTML view template extending `base.html` |
| `app/templates/admin/users.html` | Jinja2 HTML view template extending `base.html` |
| `app/templates/auth/change_password.html` | Jinja2 HTML view template extending `base.html` |
| `app/templates/auth/forgot_password.html` | Jinja2 HTML view template extending `base.html` |
| `app/templates/auth/login.html` | Jinja2 HTML view template extending `base.html` |
| `app/templates/auth/register.html` | Jinja2 HTML view template extending `base.html` |
| `app/templates/auth/reset_password.html` | Jinja2 HTML view template extending `base.html` |
| `app/templates/auth/verify.html` | Jinja2 HTML view template extending `base.html` |
| `app/templates/base.html` | Master Jinja2 shell with Google Fonts, responsive nav, breadcrumbs & live toast stack |
| `app/templates/employer/applicants.html` | Jinja2 HTML view template extending `base.html` |
| `app/templates/employer/company.html` | Jinja2 HTML view template extending `base.html` |
| `app/templates/employer/dashboard.html` | Jinja2 HTML view template extending `base.html` |
| `app/templates/employer/job_form.html` | Jinja2 HTML view template extending `base.html` |
| `app/templates/errors/403.html` | Jinja2 HTML view template extending `base.html` |
| `app/templates/errors/404.html` | Jinja2 HTML view template extending `base.html` |
| `app/templates/errors/500.html` | Jinja2 HTML view template extending `base.html` |
| `app/templates/jobs/detail.html` | Jinja2 HTML view template extending `base.html` |
| `app/templates/jobs/list.html` | Jinja2 HTML view template extending `base.html` |
| `app/templates/landing.html` | Clean SaaS landing page with split hero, 5-dimension matrix, KPI strip & featured jobs |
| `app/templates/macros/ui.html` | Reusable Jinja2 UI macros (`ui_breadcrumbs`, `ui_avatar`, `ui_badge`, `match_score_widget`, `role_sidebar`) |
| `app/templates/seeker/applications.html` | Jinja2 HTML view template extending `base.html` |
| `app/templates/seeker/notifications.html` | Jinja2 HTML view template extending `base.html` |
| `app/templates/seeker/profile.html` | Jinja2 HTML view template extending `base.html` |
| `app/templates/seeker/saved.html` | Jinja2 HTML view template extending `base.html` |
| `app/templates/seeker/skills_guidance.html` | Jinja2 HTML view template extending `base.html` |
| `app/validation.py` | Pure-Python validation & role normalization rules (zero Flask/DB dependency) |
| `config.py` | App configuration (`Config`, `TestingConfig`) supporting `DB_*` & `MYSQL_*` with no hardcoded secrets |
| `features/environment.py` | Behave BDD Gherkin feature / step definitions |
| `features/steps/jobmart_steps.py` | Behave BDD Gherkin feature / step definitions |
| `features/stories_01_06_auth.feature` | Behave BDD Gherkin feature / step definitions |
| `features/stories_07_12_profiles_jobs.feature` | Behave BDD Gherkin feature / step definitions |
| `features/stories_13_20_applications_discovery.feature` | Behave BDD Gherkin feature / step definitions |
| `features/stories_21_25_matching.feature` | Behave BDD Gherkin feature / step definitions |
| `features/stories_26_30_employer_admin.feature` | Behave BDD Gherkin feature / step definitions |
| `README.md` | Project setup, MySQL `flask_crud` setup, test commands, and architecture overview |
| `requirements.txt` | Python dependencies (`Flask`, `PyMySQL`, `python-dotenv`, `cryptography`, `Werkzeug`, `pytest`, `behave`, `sentence-transformers`) |
| `run.py` | Flask CLI/server entry point calling `create_app()` |
| `schema.sql` | Unified MySQL 8 / InnoDB DDL across all 13 relational tables |
| `tests/__init__.py` | Automated TDD unit / integration test module |
| `tests/conftest.py` | Automated TDD unit / integration test module |
| `tests/integration/test_routes_and_stories.py` | Automated TDD unit / integration test module |
| `tests/unit/test_core_rules_and_validation.py` | Automated TDD unit / integration test module |
| `tests/unit/test_github_validation_and_models.py` | Automated TDD unit / integration test module |
| `tests/unit/test_matching.py` | Automated TDD unit / integration test module |
| `uploads/.gitkeep` | Private directory for uploaded CVs (kept outside `app/static/`) |

---

## Part 2: Folders & Files to Remove from the Old GitHub Repo

Remove these redundant/broken paths from your old GitHub clone (`AI_40A_Group_5_Job-Marketplace`) so only clean files remain:
- `README (1).md` -> keep `README.md`
- `app/application_rules.py`, `app/applications_feature.py`, `app/job_filters.py` -> replaced by `app/validation.py`, `app/models/job_model.py`, `app/models/application_model.py`
- `app/controllers/{application,applicationcontrollers,applicant_controller,cv_controller,search_controller,candidate_controller,company_controller}.py` -> consolidated into 6 domain controllers inheriting `base_controller.py`
- `app/routes/{auth/,applicant_routes,candidate_profile,candidate_routes,company,company_profile,company_routes,cv_routes,dashboard,filter_routes,search_routes}.py` -> replaced by `app/routes/__init__.py` + 6 OOP Router files
- `app/models/{application,candidate_profile,candidate_skill,company_profile,cv_model,job,search_model,user}.py` -> replaced by 6 domain models inheriting `base_model.py`
- `app/database/cv_schema.sql`, `app/database/search_indexes.sql` -> merged into `schema.sql` & `app/database/schema.sql`
- `app/static/{auth,landing,seeker,company,applications,application_status}/`, `css/{cv,search}.css`, `js/{application,cv_upload,search}.js`, `reset_password.js`, `style.css` -> replaced by `tokens.css`, `styles.css`, `app.js`
- `app/templates/{register,upload,upload-cv,browse_jobs,dashboard,jobs_filter,my_jobs,skills,job_detail,job_form}.html`, `cv/`, `search/`, `applications/`, `application_status/`, `auth/resend_verify.html`, `auth/verification_*.html` -> replaced by `app/templates/{admin,auth,employer,errors,jobs,macros,seeker}/`
- `app/tests/`, `app/features/`, `app/pytest.ini`, `tests/applications/`, `tests/bdd/`, `tests/test_*.py` -> consolidated into `tests/{unit,integration}/` and `features/`

---

## Part 3: Where Every User Story Code Lives (Stories 1–30 × All 5 Layers)

### Story 1: Registration
_Valid details create a hashed-password account; duplicates rejected_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/schema.sql` (L7–L18) — MySQL users table
  - `JobMart-Updated/app/routes/auth_routes.py` (L172–L186) — POST /api/auth/register
  - `JobMart-Updated/app/controllers/auth_controller.py` (L75–L119) — AuthController.register
  - `JobMart-Updated/app/validation.py` (L67–L94) — Pure-Python registration validation
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/auth/register.html` (L1–L44) — Registration HTML template
  - `JobMart-Updated/app/static/css/tokens.css` (L1–L88) — Design tokens (neutrals, cobalt, semantic)
  - `JobMart-Updated/app/static/css/styles.css` (L295–L375) — Auth card, inputs & validation CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/unit/test_github_validation_and_models.py` (L40–L72) — GitHub role & password unit tests
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L81–L98) — test_story_01
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L236–L279) — Password toggle & inline validation JS
  - `JobMart-Updated/app/static/js/app.js` (L761–L782) — Submit loading state JS
  - `JobMart-Updated/app/templates/auth/register.html` (L10–L36) — CSRF + loading form attributes
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_01_06_auth.feature` (L3–L10) — @story_01 scenario
  - `JobMart-Updated/features/steps/jobmart_steps.py` (L59–L69) — step_register

### Story 2: Email Verification
_Expiring single-use link verifies the account_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/schema.sql` (L19–L30) — MySQL tokens table
  - `JobMart-Updated/app/routes/auth_routes.py` (L188–L191) — GET /api/auth/verify/<token>
  - `JobMart-Updated/app/controllers/auth_controller.py` (L121–L130) — verify_email_token
  - `JobMart-Updated/app/services/mailer.py` (L10–L42) — Mailer.send_or_log service
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/auth/verify.html` (L1–L23) — Verification result HTML
  - `JobMart-Updated/app/static/css/styles.css` (L953–L988) — State banner & toast feedback CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L101–L112) — test_story_02
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L48–L72) — showToast() feedback helper JS
  - `JobMart-Updated/app/static/js/app.js` (L228–L234) — Toast dismiss state JS
  - `JobMart-Updated/app/templates/base.html` (L72–L85) — Live toast container
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_01_06_auth.feature` (L12–L19) — @story_02 scenario
  - `JobMart-Updated/features/steps/jobmart_steps.py` (L72–L75) — step_verify_link

### Story 3: Login
_Correct details start a session; errors reveal nothing_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/app/routes/auth_routes.py` (L166–L216) — /api/auth/session, login & logout
  - `JobMart-Updated/app/controllers/auth_controller.py` (L132–L150) — AuthController.login
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/auth/login.html` (L1–L33) — Login HTML template
  - `JobMart-Updated/app/static/css/styles.css` (L295–L375) — Auth layout & password toggle CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L115–L124) — test_story_03
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L228–L279) — Password reveal, validation & toast JS
  - `JobMart-Updated/app/static/js/app.js` (L761–L782) — Sign-in loading lock JS
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_01_06_auth.feature` (L20–L30) — @story_03 scenario
  - `JobMart-Updated/features/steps/jobmart_steps.py` (L78–L85) — step_login

### Story 4: Reset Password
_Emailed expiring token sets a new password_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/schema.sql` (L19–L30) — tokens(purpose='reset')
  - `JobMart-Updated/app/routes/auth_routes.py` (L218–L231) — /api/auth/forgot-password & reset
  - `JobMart-Updated/app/controllers/auth_controller.py` (L152–L184) — Reset token workflow
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/auth/forgot_password.html` (L1–L28) — Forgot password HTML
  - `JobMart-Updated/app/templates/auth/reset_password.html` (L1–L17) — Reset password HTML
  - `JobMart-Updated/app/static/css/styles.css` (L295–L375) — Auth form & input CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L127–L137) — test_story_04
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L236–L279) — Password reveal & validation JS
  - `JobMart-Updated/app/static/js/app.js` (L761–L782) — Form loading lock JS
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_01_06_auth.feature` (L31–L39) — @story_04 scenario
  - `JobMart-Updated/features/steps/jobmart_steps.py` (L88–L110) — Reset password steps

### Story 5: Role-Based Access
_Each role reaches only its own pages_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/app/auth.py` (L17–L56) — Role aliases & role_required
  - `JobMart-Updated/app/controllers/auth_controller.py` (L24–L60) — login_required & role_required
  - `JobMart-Updated/app/__init__.py` (L50–L104) — CSRF, user loader & register_routes
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/errors/403.html` (L1–L17) — 403 Forbidden HTML
  - `JobMart-Updated/app/templates/macros/ui.html` (L159–L185) — Role-specific sidebar HTML
  - `JobMart-Updated/app/static/css/styles.css` (L80–L202) — App shell, breadcrumbs & nav CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L140–L146) — test_story_05
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L103–L141) — Active role nav & dropdown state JS
  - `JobMart-Updated/app/templates/base.html` (L23–L66) — Role navigation & user menu
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_01_06_auth.feature` (L40–L48) — @story_05 scenario

### Story 6: Change Password
_Old password checked before saving new one_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/app/routes/auth_routes.py` (L233–L242) — POST /api/auth/change-password
  - `JobMart-Updated/app/controllers/auth_controller.py` (L186–L204) — AuthController.change_password
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/auth/change_password.html` (L1–L25) — Change password HTML
  - `JobMart-Updated/app/static/css/styles.css` (L295–L375) — Security form & input CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L149–L158) — test_story_06
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L236–L279) — Password reveal & validation JS
  - `JobMart-Updated/app/static/js/app.js` (L761–L782) — Submit loading state JS
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_01_06_auth.feature` (L49–L55) — @story_06 scenario
  - `JobMart-Updated/features/steps/jobmart_steps.py` (L113–L120) — step_change_pw

### Story 7: Candidate Profile
_Seeker creates and edits profile_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/schema.sql` (L31–L43) — candidate_profiles table
  - `JobMart-Updated/app/routes/profile_routes.py` (L140–L158) — GET/POST /api/seeker/profile
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/seeker/profile.html` (L10–L74) — Seeker profile form HTML
  - `JobMart-Updated/app/static/css/styles.css` (L623–L674) — Workspace layout & sidebar CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L161–L172) — test_story_07
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L362–L396) — Async fetch /api/seeker/profile JS
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_07_12_profiles_jobs.feature` (L3–L12) — @story_07 scenario
  - `JobMart-Updated/features/steps/jobmart_steps.py` (L129–L144) — step_save_seeker_profile

### Story 8: Skills Management
_Add and remove skills without duplicates_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/schema.sql` (L56–L83) — skills & candidate_skills tables
  - `JobMart-Updated/app/routes/profile_routes.py` (L160–L179) — GET/POST/DELETE /api/seeker/skills
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/seeker/profile.html` (L76–L108) — Skill chips & add form HTML
  - `JobMart-Updated/app/static/css/styles.css` (L750–L759) — Skill chip component CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L175–L187) — test_story_08
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L398–L497) — renderSkillChips() + DELETE/POST JS
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_07_12_profiles_jobs.feature` (L14–L23) — @story_08 scenario
  - `JobMart-Updated/features/steps/jobmart_steps.py` (L147–L165) — Add/remove skill steps

### Story 9: Company Profile
_Employer creates and edits company_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/schema.sql` (L44–L55) — companies table
  - `JobMart-Updated/app/routes/profile_routes.py` (L194–L208) — GET/POST /api/employer/company
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/employer/company.html` (L1–L47) — Company profile HTML
  - `JobMart-Updated/app/static/css/styles.css` (L429–L459) — Card surface & elevation CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L190–L201) — test_story_09
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L691–L722) — data-api-company-form fetch JS
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_07_12_profiles_jobs.feature` (L25–L33) — @story_09 scenario
  - `JobMart-Updated/features/steps/jobmart_steps.py` (L168–L181) — step_save_company

### Story 10: Post a Job
_Validated job with required skills is published_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/schema.sql` (L84–L111) — jobs & job_skills tables
  - `JobMart-Updated/app/routes/job_routes.py` (L263–L269) — POST /api/employer/jobs
  - `JobMart-Updated/app/models/job_model.py` (L58–L94) — JobModel.create_job
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/employer/job_form.html` (L1–L98) — Job posting form HTML
  - `JobMart-Updated/app/static/css/styles.css` (L300–L375) — Form grid & field validation CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L204–L217) — test_story_10
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L761–L782) — Form loading & validation state JS
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_07_12_profiles_jobs.feature` (L35–L42) — @story_10 scenario
  - `JobMart-Updated/features/steps/jobmart_steps.py` (L184–L202) — step_publish_job

### Story 11: Manage Postings
_Owner edits, closes or deletes own jobs_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/app/routes/job_routes.py` (L272–L293) — PUT/DELETE/PATCH /api/employer/jobs/<id>
  - `JobMart-Updated/app/models/job_model.py` (L96–L150) — update_job / set_job_status / delete_job
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/employer/dashboard.html` (L31–L102) — Employer postings table HTML
  - `JobMart-Updated/app/static/css/styles.css` (L805–L861) — Sortable table & bulk action bar CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L220–L233) — test_story_11
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L180–L226) — Sortable columns & bulk selection JS
  - `JobMart-Updated/app/static/js/app.js` (L604–L632) — Live status badge toggle JS
  - `JobMart-Updated/app/static/js/app.js` (L784–L832) — Accessible delete modal JS
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_07_12_profiles_jobs.feature` (L44–L55) — @story_11 scenario
  - `JobMart-Updated/features/steps/jobmart_steps.py` (L205–L246) — Edit/Close/Delete steps

### Story 12: Browse Jobs
_Open jobs listed with detail page_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/app/routes/job_routes.py` (L219–L236) — GET /api/jobs & /api/jobs/<id>
  - `JobMart-Updated/app/models/job_model.py` (L152–L167) — JobModel.get_job_by_id
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/jobs/list.html` (L74–L133) — Open jobs list HTML
  - `JobMart-Updated/app/templates/jobs/detail.html` (L1–L66) — Job detail page HTML
  - `JobMart-Updated/app/static/css/styles.css` (L576–L604) — Job feed & card surface CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L236–L243) — test_story_12
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L281–L292) — Match ring breakdown toggle JS
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_07_12_profiles_jobs.feature` (L57–L63) — @story_12 scenario
  - `JobMart-Updated/features/steps/jobmart_steps.py` (L249–L252) — step_open_first_job

### Story 13: CV Upload
_Type and size checked; file private_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/app/routes/profile_routes.py` (L100–L113) — Private CV upload/download
  - `JobMart-Updated/app/routes/profile_routes.py` (L182–L192) — POST /api/seeker/cv
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/seeker/profile.html` (L110–L130) — CV upload card HTML
  - `JobMart-Updated/app/static/css/styles.css` (L953–L988) — Upload status banner & toast CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L246–L260) — test_story_13
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L294–L313) — CV file type & size validation JS
  - `JobMart-Updated/app/templates/seeker/profile.html` (L114–L128) — Private download & file checks
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_13_20_applications_discovery.feature` (L3–L16) — @story_13 scenario
  - `JobMart-Updated/features/steps/jobmart_steps.py` (L255–L280) — CV upload & privacy steps

### Story 14: Job Application
_One application per job_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/schema.sql` (L112–L125) — applications UNIQUE(job_id, user_id)
  - `JobMart-Updated/app/routes/application_routes.py` (L145–L153) — POST /api/jobs/<id>/apply
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/jobs/detail.html` (L78–L107) — Application cover note card HTML
  - `JobMart-Updated/app/static/css/styles.css` (L204–L294) — Button variants & states CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L263–L271) — test_story_14
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L522–L556) — data-api-apply-form live banner JS
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_13_20_applications_discovery.feature` (L18–L26) — @story_14 scenario
  - `JobMart-Updated/features/steps/jobmart_steps.py` (L294–L302) — step_apply_first

### Story 15: View Applicants
_Employer sees only own applicants_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/app/routes/application_routes.py` (L184–L189) — GET /api/employer/jobs/<id>/applicants
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/employer/applicants.html` (L1–L78) — Employer applicants HTML
  - `JobMart-Updated/app/static/css/styles.css` (L623–L690) — Workspace & avatar CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L274–L285) — test_story_15
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L281–L292) — Expandable applicant breakdown JS
  - `JobMart-Updated/app/templates/employer/applicants.html` (L33–L70) — Scoped applicant cards & CV link
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_13_20_applications_discovery.feature` (L28–L41) — @story_15 scenario
  - `JobMart-Updated/features/steps/jobmart_steps.py` (L305–L308) — step_view_applicants

### Story 16: Application Status
_Employer updates; seeker sees timeline_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/app/routes/application_routes.py` (L156–L201) — Seeker timeline & employer status API
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/seeker/applications.html` (L1–L55) — Application timeline HTML
  - `JobMart-Updated/app/static/css/styles.css` (L864–L890) — Status timeline steps CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L288–L298) — test_story_16
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L634–L656) — data-api-app-status live badge JS
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_13_20_applications_discovery.feature` (L43–L54) — @story_16 scenario
  - `JobMart-Updated/features/steps/jobmart_steps.py` (L311–L320) — step_update_app_status

### Story 17: Keyword Search
_Title, skill and company search_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/app/models/job_model.py` (L196–L238) — JobModel.search_jobs keyword SQL
  - `JobMart-Updated/app/routes/job_routes.py` (L219–L229) — GET /api/jobs?q=
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/landing.html` (L5–L29) — Clean SaaS hero search HTML
  - `JobMart-Updated/app/static/css/styles.css` (L460–L528) — Hero search & signature matrix CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L301–L307) — test_story_17
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L315–L322) — Sort & search state JS
  - `JobMart-Updated/app/templates/jobs/list.html` (L31–L45) — Search query state persistence
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_13_20_applications_discovery.feature` (L56–L62) — @story_17 scenario

### Story 18: Filters
_Location, type and experience combine_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/app/models/job_model.py` (L216–L248) — Combined parameterized WHERE
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/jobs/list.html` (L31–L72) — Multi-filter form bar HTML
  - `JobMart-Updated/app/static/css/styles.css` (L300–L375) — 2-column filter grid & select CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L310–L316) — test_story_18
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L315–L322) — Filter state handler JS
  - `JobMart-Updated/app/templates/jobs/list.html` (L31–L72) — Combined filter state
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_13_20_applications_discovery.feature` (L64–L69) — @story_18 scenario

### Story 19: Sort and Pagination
_Order and page keep filters_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/app/models/job_model.py` (L239–L274) — ORDER BY + LIMIT/OFFSET
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/jobs/list.html` (L134–L150) — Sort & pagination HTML
  - `JobMart-Updated/app/static/css/styles.css` (L1032–L1039) — Pagination bar CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L319–L325) — test_story_19
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L315–L322) — Sort change auto-submit JS
  - `JobMart-Updated/app/templates/jobs/list.html` (L134–L150) — Query-preserving pagination URLs
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_13_20_applications_discovery.feature` (L71–L76) — @story_19 scenario

### Story 20: Save Jobs
_Save, list and unsave_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/schema.sql` (L126–L134) — saved_jobs table
  - `JobMart-Updated/app/routes/job_routes.py` (L239–L253) — POST /api/jobs/<id>/save & list
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/seeker/saved.html` (L1–L48) — Saved jobs list HTML
  - `JobMart-Updated/app/static/css/styles.css` (L429–L459) — Saved job card CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L328–L337) — test_story_20
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L340–L360) — data-async-save toggle JS
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_13_20_applications_discovery.feature` (L78–L87) — @story_20 scenario

### Story 21: Rule-Based Match
_Five weighted scores total 0 to 100_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/app/matching/rules.py` (L44–L225) — 5 weighted dimension scorers
  - `JobMart-Updated/app/routes/matching_routes.py` (L87–L95) — GET /api/match/<id>
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/macros/ui.html` (L52–L85) — Circular SVG match ring HTML
  - `JobMart-Updated/app/static/css/styles.css` (L761–L803) — SVG match ring & progress bars CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/unit/test_core_rules_and_validation.py` (L23–L44) — Weight sum & bounds tests
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L340–L349) — test_story_21
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L281–L292) — Expandable match score panel JS
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_21_25_matching.feature` (L3–L14) — @story_21 scenario

### Story 22: Notifications
_Status changes notify; mark as read_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/schema.sql` (L151–L161) — notifications table
  - `JobMart-Updated/app/routes/application_routes.py` (L162–L181) — /api/notifications/*
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/seeker/notifications.html` (L1–L52) — Notifications list HTML
  - `JobMart-Updated/app/static/css/styles.css` (L721–L740) — Accessible status badge CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L352–L364) — test_story_22
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L558–L602) — Live #header-unread-badge & read JS
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_21_25_matching.feature` (L16–L29) — @story_22 scenario
  - `JobMart-Updated/features/steps/jobmart_steps.py` (L329–L336) — step_mark_all_notif

### Story 23: Semantic Matching
_Similar skills earn partial credit (all-MiniLM-L6-v2 + ESCO/O*NET)_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/app/matching/semantic.py` (L55–L137) — SemanticSkillScorer
  - `JobMart-Updated/app/matching/taxonomy.py` (L67–L126) — ESCO/O*NET graph lookup
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/jobs/detail.html` (L31–L43) — Scoring level selector HTML
  - `JobMart-Updated/app/static/css/styles.css` (L953–L968) — Stale/fallback & partial notice CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/unit/test_matching.py` (L94–L116) — Semantic & taxonomy unit tests
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L367–L377) — test_story_23
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L281–L292) — Mode breakdown toggle JS
  - `JobMart-Updated/app/templates/jobs/detail.html` (L31–L43) — Mode switch state (rules/semantic/hybrid)
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_21_25_matching.feature` (L31–L41) — @story_23 scenario
  - `JobMart-Updated/features/steps/jobmart_steps.py` (L339–L347) — step_import_taxonomy

### Story 24: Match Explanation
_Matched, partial, missing shown_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/app/matching/explain.py` (L91–L219) — evaluate_match explanation builder
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/macros/ui.html` (L87–L157) — Matched/Partial/Missing HTML
  - `JobMart-Updated/app/static/css/styles.css` (L792–L803) — Dimension breakdown bar CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L367–L377) — test_story_24
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L281–L292) — Expandable breakdown DOM toggle JS
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_21_25_matching.feature` (L43–L51) — @story_24 scenario

### Story 25: Skill Guidance
_Suggests skills missing for target jobs_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/app/matching/explain.py` (L222–L295) — suggest_skill_guidance
  - `JobMart-Updated/app/routes/matching_routes.py` (L79–L84) — GET /api/seeker/guidance
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/seeker/skills_guidance.html` (L1–L65) — Skill gap guidance table HTML
  - `JobMart-Updated/app/static/css/styles.css` (L805–L861) — Guidance table & badge CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/unit/test_matching.py` (L118–L128) — test_skill_guidance_ranks_missing
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L380–L389) — test_story_25
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L499–L520) — data-api-quick-skill add JS
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_21_25_matching.feature` (L53–L61) — @story_25 scenario

### Story 26: Employer Dashboard
_Counts of jobs and applicants_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/app/routes/job_routes.py` (L256–L260) — GET /api/employer/dashboard
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/employer/dashboard.html` (L1–L102) — Dashboard metric cards & table HTML
  - `JobMart-Updated/app/static/css/styles.css` (L605–L622) — Tabular stat card CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L392–L401) — test_story_26
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L604–L632) — Async status updates in table JS
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_26_30_employer_admin.feature` (L3–L12) — @story_26 scenario

### Story 27: Applicant Ranking
_Sorted by score with reasons_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/app/routes/matching_routes.py` (L98–L106) — GET /api/employer/jobs/<id>/rank
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/employer/applicants.html` (L1–L78) — Ranked applicant cards HTML
  - `JobMart-Updated/app/static/css/styles.css` (L761–L803) — Applicant match ring & bars CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L404–L419) — test_story_27
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L281–L292) — Expandable score breakdown JS
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_26_30_employer_admin.feature` (L14–L29) — @story_27 scenario
  - `JobMart-Updated/features/steps/jobmart_steps.py` (L350–L353) — step_rank_applicants_api

### Story 28: Matching Evaluation
_Precision@K, NDCG@K and ablation report on team CSV pairs_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/app/matching/evaluate.py` (L59–L182) — Precision@K, NDCG@K, ablation
  - `JobMart-Updated/app/routes/matching_routes.py` (L140–L174) — /api/admin/evaluation/*
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/admin/evaluation.html` (L1–L103) — CSV importer & ablation table HTML
  - `JobMart-Updated/app/static/css/styles.css` (L805–L861) — Ablation metrics data table CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/unit/test_matching.py` (L130–L170) — IR metrics & non-fabrication tests
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L422–L440) — test_story_28
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L324–L338) — CSV pre-flight validation JS
  - `JobMart-Updated/app/templates/admin/evaluation.html` (L53–L100) — Waiting-for-data & CSV state
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_26_30_employer_admin.feature` (L31–L40) — @story_28 scenario
  - `JobMart-Updated/features/steps/jobmart_steps.py` (L356–L368) — step_import_pairs

### Story 29: User Management
_Admin searches and deactivates users_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/app/routes/admin_routes.py` (L92–L111) — GET /api/admin/users & toggle
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/admin/users.html` (L1–L100) — Admin user directory HTML
  - `JobMart-Updated/app/static/css/styles.css` (L805–L861) — Admin directory table CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L443–L450) — test_story_29
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L658–L689) — data-api-user-toggle instant badge JS
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_26_30_employer_admin.feature` (L42–L51) — @story_29 scenario
  - `JobMart-Updated/features/steps/jobmart_steps.py` (L371–L379) — step_deactivate_user

### Story 30: Moderation and Logs
_Admin removes jobs; actions logged_

- **1. Backend development (Database & API)**
  - `JobMart-Updated/schema.sql` (L162–L172) — audit_logs table
  - `JobMart-Updated/app/routes/admin_routes.py` (L114–L130) — /api/admin/moderation & moderate
- **2. Frontend development (Design: HTML + CSS)**
  - `JobMart-Updated/app/templates/admin/moderation_logs.html` (L1–L104) — Moderation & audit logs HTML
  - `JobMart-Updated/app/static/css/styles.css` (L805–L861) — Audit log table & status CSS
- **3. TDD Testing**
  - `JobMart-Updated/tests/integration/test_routes_and_stories.py` (L453–L462) — test_story_30
- **4. Frontend Development (API integration & state: JS)**
  - `JobMart-Updated/app/static/js/app.js` (L724–L759) — data-api-job-moderate live badge JS
- **5. BDD Testing**
  - `JobMart-Updated/features/stories_26_30_employer_admin.feature` (L53–L58) — @story_30 scenario
  - `JobMart-Updated/features/steps/jobmart_steps.py` (L382–L390) — step_moderate_first
