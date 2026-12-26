# JobMart (Jobmart Nepal)

*Your Career. Our Priority.*

JobMart is a job marketplace web application that connects job seekers and employers in Nepal. It includes explainable candidate–job matching, application tracking and an admin panel.

Built for the **ST4005CMD Integrative Project** by **AI 40A, Group 5**.

## Features

**Job seekers**
- Register, verify email, log in, and reset or change password
- Build a profile with skills, photo and CV (PDF, DOCX or TXT, 5 MB max by default)
- Search jobs by title, skill or company, then filter and sort
- Save jobs, apply, and track application status and notifications
- See why a job matches and which skills to learn next

**Employers**
- Create a company profile with a logo
- Post, edit, close and delete jobs
- Review applicants, update their status and add interview details

**Admins**
- Manage users and verify companies
- Moderate jobs and handle job reports
- View alerts and audit logs
- Evaluate matching quality with Precision@K, NDCG@K and ablation

## How matching works

Each candidate gets a score out of 100 for a job:

| Factor      | Weight |
|-------------|-------:|
| Skills      | 40 |
| Experience  | 20 |
| Education   | 15 |
| Location    | 15 |
| Preferences | 10 |

Similar skills can earn partial credit using a skill taxonomy and text similarity. Neural (transformer) matching is optional.

## Tech stack

- **Backend:** Python, Flask
- **Database:** MySQL 8 / MariaDB (PyMySQL)
- **Frontend:** Jinja2 templates, CSS, JavaScript
- **Testing:** pytest, Behave

The code follows an object-oriented, layered structure: **Routes → Controllers → Models → Database**.

## Project structure

```
├── app/
│   ├── controllers/   # Business logic
│   ├── models/        # Database queries
│   ├── routes/        # Flask blueprints
│   ├── matching/      # Matching, explanations, evaluation
│   ├── services/      # Email delivery
│   ├── migrations/    # Extra SQL scripts
│   ├── templates/     # HTML pages
│   └── static/        # CSS, JavaScript, images
├── features/          # Behave (BDD) scenarios
├── tests/             # pytest unit and integration tests
├── uploads/           # Private CV uploads
├── config.py          # Configuration
├── schema.sql         # Database schema
└── run.py             # Entry point
```

## Getting started

### Prerequisites
- Python 3.10 or newer
- MySQL 8 or MariaDB
- Git

### 1. Clone the repository
```bash
git clone https://github.com/Project-JobfMart/AI_40A_Group_5_Job-Marketplace.git
cd AI_40A_Group_5_Job-Marketplace
```

### 2. Create a virtual environment and install packages
```bash
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
```

### 3. Configure environment variables
Copy `.env.example` to `.env`, then set your `SECRET_KEY` and MySQL details. For local development, also add:
```
FLASK_DEBUG=1
```

### 4. Set up the database
Create the database in MySQL:
```sql
CREATE DATABASE flask_crud;
```
Then create the tables:
```bash
flask --app run init-db
mysql -u root -p flask_crud < app/migrations/create_admin_alerts.sql
```
The second command creates the admin alerts table. In PowerShell, run it from Command Prompt instead, or run the SQL file in MySQL Workbench.

### 5. Create an admin account
```bash
flask --app run create-admin
```

### 6. Run the app
```bash
python run.py
```
Open http://127.0.0.1:5000

## Email verification and password reset

In debug mode (`FLASK_DEBUG=1`), the verification and reset links appear on the page, so no email setup is needed. To send real emails, fill in the `MAIL_*` values in `.env`.

Never enable debug mode on a public server.

## Optional: neural matching

```bash
pip install -r requirements-semantic.txt
```
Then set the environment variable `ENABLE_TRANSFORMER=1`.

## Running tests

```bash
pytest      # unit and integration tests
behave      # user story scenarios
```

## Team

- Aakash Baral
- Rachana Bhusal
- Ribisha Adhikari
- Safal Bhandari
- Safal Karki