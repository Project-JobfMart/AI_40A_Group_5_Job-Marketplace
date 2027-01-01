<div align="center">

<img src="app/static/image/jobmart-logo.png" alt="JobMart Nepal logo" width="130">

# JobMart Nepal

**Your Career. Our Priority.**

A job marketplace that matches people to jobs by their skills, and explains every score.

![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.0-000000?logo=flask&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-8-4479A1?logo=mysql&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-pytest%20%7C%20Behave-0A9EDC)

[Features](#-features) · [Matching](#-how-matching-works) · [Setup](#-getting-started) · [Tests](#-testing) · [Team](#-team)

</div>

---

## ✨ Features

| 👤 Job seekers | 🏢 Employers | 🛡️ Admins |
|---|---|---|
| Register and verify email | Manage company profile and logo | Manage users |
| Build a profile with skills, CV and photo | Post, edit, close and delete jobs | Moderate jobs |
| Search, filter and save jobs | Review applicants | Verify companies |
| Apply and track applications | Update application status | Handle job reports and alerts |
| See match scores and skill guidance | Schedule interviews | View audit logs |
| Get notifications | See applicants ranked by match | Evaluate matching and manage skill taxonomy |

## 🎯 How matching works

Every match is scored **out of 100** and comes with a plain explanation.

| Factor | Weight |
|---|:---:|
| Skills | 40 |
| Experience | 20 |
| Education | 15 |
| Location | 15 |
| Preferences | 10 |

Skills can be compared in three ways:

| Mode | What counts |
|---|---|
| `rules` | Exact skill matches only |
| `semantic` | Exact matches, plus partial credit for similar skills |
| `hybrid` *(default on web pages)* | Semantic matching, plus related skills from the skill taxonomy |

### Neural matching (optional)

By default, similarity is based on the text of the skill names. To use the `all-MiniLM-L6-v2` neural model, add this to `.env`:

```env
ENABLE_TRANSFORMER=1
```

Install the extra package with `pip install -r requirements-semantic.txt`. The model is downloaded the first time it is used.

## 🧱 Architecture

```mermaid
flowchart LR
    A[Browser] --> B[Routes]
    B --> C[Controllers]
    C --> D[Models]
    D --> E[(MySQL)]
    C --> F[Matching engine]
    C --> G[Email service]
    B --> H[Jinja templates]
```

**Built with:** Python · Flask 3 · MySQL 8 / MariaDB · PyMySQL · Jinja · CSS · JavaScript · sentence-transformers

## 🔒 Security

- Passwords are stored as salted hashes
- CSRF protection on all state-changing requests
- Role-based access for seekers, employers and admins
- Login is blocked for 15 minutes after repeated wrong passwords
- Database queries use parameters
- CVs are stored outside the public folder

## 🚀 Getting started

**You need:** Python 3 and a running MySQL or MariaDB server.

**1. Clone the repository**

```bash
git clone https://github.com/Project-JobfMart/AI_40A_Group_5_Job-Marketplace.git
cd AI_40A_Group_5_Job-Marketplace
```

**2. Create a virtual environment and install packages**

```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

**3. Create the database**

```sql
CREATE DATABASE flask_crud CHARACTER SET utf8mb4;
```

**4. Configure your environment**

Copy `.env.example` to `.env`, then set `SECRET_KEY` and your `DB_*` values. For local development, add `FLASK_DEBUG=1`.

**5. Create the tables and an admin account**

```bash
flask --app run init-db
flask --app run create-admin
```

**Safe database migrations (existing databases)**

When pulling new schema changes against an existing MySQL 8, MariaDB, or TiDB Cloud database, run the idempotent migration script instead of re-importing `schema.sql`:

The migration also upgrades legacy job-report statuses, converting `open` to `pending`.

```bash
python scripts/migrate_db.py --dry-run   # preview changes without modifying data
python scripts/migrate_db.py             # apply missing tables, columns, and indexes
python scripts/migrate_db.py --tidb      # apply against TiDB Cloud using TIDB_* env vars
python scripts/seed_db.py                # optional: load idempotent demo data
```

**6. Run the app**

```bash
python run.py
```

Open **http://127.0.0.1:5000** 🎉

### 📧 Email

Set the `MAIL_*` values in `.env` to send verification and password reset emails.

Without a mail server, `FLASK_DEBUG=1` shows the link on the page instead.

> ⚠️ Never use debug mode on a live server.

## 🧪 Testing

```bash
pytest     # unit and integration tests
behave     # BDD scenarios
```

## 📁 Project structure

```text
├── app/
│   ├── routes/         URL rules
│   ├── controllers/    application logic
│   ├── models/         database queries
│   ├── matching/       scoring and explanations
│   ├── services/       email
│   ├── templates/      HTML pages
│   └── static/         CSS, JavaScript and images
├── features/           BDD scenarios
├── tests/              unit and integration tests
├── config.py           settings
├── schema.sql          database tables
└── run.py              entry point
```

## 👥 Team

**AI 40A · Group 5**

- Aakash Baral
- Rachana Bhusal
- Ribisha Adhikari
- Safal Bhandari
- Safal Karki

---

<div align="center">

Made for the **ST4005CMD Integrative Project** · Softwarica College / Coventry University

</div>
