
# JobMart Nepal

A job marketplace web application with skill-based job matching, built with Flask and MySQL.

ST4005CMD Integrative Project, AI 40A Group 5.

## Features

**Job seekers**
- Register, verify email, log in, reset and change password
- Create a profile, add skills, upload a CV and photo
- Search, filter, save and apply for jobs
- Track applications and notifications
- See match scores and skill guidance

**Employers**
- Manage a company profile and logo
- Post, edit, close and delete jobs
- Review applicants, update their status and schedule interviews

**Admins**
- Manage users and moderate jobs
- Verify companies, handle job reports and alerts
- View logs and matching evaluation
- Manage the skill taxonomy

## Job matching

Each match is scored out of 100 and comes with an explanation.

| Factor | Weight |
|---|---|
| Skills | 40 |
| Experience | 20 |
| Education | 15 |
| Location | 15 |
| Preferences | 10 |

There are three modes: `rules`, `semantic` and `hybrid`. Web pages use `hybrid` by default.

## Tech stack

- Python, Flask 3
- MySQL 8 or MariaDB, with PyMySQL
- Jinja templates, CSS, JavaScript
- pytest and Behave for testing
- sentence-transformers (optional)

## Project structure

```
app/
  routes/        URL rules
  controllers/   application logic
  models/        database queries
  matching/      scoring and explanations
  services/      email
  templates/     HTML pages
  static/        CSS and JavaScript
tests/           unit and integration tests
features/        BDD scenarios
config.py        settings
schema.sql       database tables
run.py           entry point
```

## Setup

You need Python 3 and a running MySQL or MariaDB server.

1. Clone the repository.

   ```bash
   git clone https://github.com/Project-JobfMart/AI_40A_Group_5_Job-Marketplace.git
   cd AI_40A_Group_5_Job-Marketplace
   ```

2. Create a virtual environment and install the packages.

   ```bash
   python -m venv venv
   source venv/bin/activate      # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Create the database.

   ```sql
   CREATE DATABASE flask_crud CHARACTER SET utf8mb4;
   ```

4. Copy `.env.example` to `.env`. Set `SECRET_KEY` and your `DB_*` values. For local development, add `FLASK_DEBUG=1`.

5. Create the tables and an admin account.

   ```bash
   flask --app run init-db
   flask --app run create-admin
   ```

6. Start the app and open http://127.0.0.1:5000.

   ```bash
   python run.py
   ```

## Email

To send verification and password reset emails, set the `MAIL_*` values in `.env`.

Without a mail server, use `FLASK_DEBUG=1` so the app can show the link on the page. Never use debug mode on a live server.

## Neural matching (optional)

```bash
pip install -r requirements-semantic.txt
```

Then add `ENABLE_TRANSFORMER=1` to `.env`. Without it, a lighter text similarity method is used.

## Tests

```bash
pytest     # unit and integration tests
behave     # BDD scenarios
```
