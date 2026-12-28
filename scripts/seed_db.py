"""Safe, idempotent demo seed script for JobMart Nepal.

Populates realistic Nepal-based sample data (companies, jobs, skills,
skill_taxonomy relations, candidate profiles, applications, notifications,
evaluation pairs, admin alerts, and a sample job report) so every page of
the web app can be demonstrated immediately.

Rules:
- Never deletes, drops, or truncates existing rows.
- Never modifies existing non-demo accounts.
- Safe to run repeatedly on MySQL 8, MariaDB, and TiDB Cloud.

Usage:
    python seed_db.py         # Seed local/default database (DB_* / MYSQL_*)
    python seed_db.py --tidb  # Seed TiDB Cloud database (TIDB_*)
"""

import argparse
import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pymysql
from dotenv import load_dotenv
from pymysql.cursors import DictCursor
from werkzeug.security import generate_password_hash

BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env")

DEMO_PASSWORD = "DemoPass123!"

SKILLS: List[Tuple[str, str, str]] = [
    ("Python", "Technical", "ESCO:python"),
    ("Flask", "Technical", "ESCO:flask"),
    ("Django", "Technical", "ESCO:django"),
    ("FastAPI", "Technical", "ESCO:fastapi"),
    ("SQL", "Technical", "ESCO:sql"),
    ("MySQL", "Technical", "ESCO:mysql"),
    ("PostgreSQL", "Technical", "ESCO:postgresql"),
    ("JavaScript", "Technical", "ESCO:javascript"),
    ("React", "Technical", "ESCO:react"),
    ("HTML", "Technical", "ESCO:html"),
    ("CSS", "Technical", "ESCO:css"),
    ("Git", "Technical", "ESCO:git"),
    ("Docker", "Technical", "ESCO:docker"),
    ("REST API", "Technical", "ESCO:rest-api"),
    ("Linux", "Technical", "ESCO:linux"),
    ("Pandas", "Data", "ESCO:pandas"),
    ("Data Analysis", "Data", "ESCO:data-analysis"),
    ("Power BI", "Data", "ESCO:power-bi"),
    ("Machine Learning", "AI", "ESCO:machine-learning"),
    ("Communication", "Soft Skill", "ESCO:communication"),
]

TAXONOMY_RELATIONS: List[Tuple[str, str, str, float, str]] = [
    ("Flask", "Django", "related_framework", 0.780, "ESCO"),
    ("Flask", "FastAPI", "related_framework", 0.820, "ESCO"),
    ("Django", "FastAPI", "related_framework", 0.740, "ESCO"),
    ("MySQL", "PostgreSQL", "equivalent_database", 0.850, "ESCO"),
    ("MySQL", "SQL", "broader_skill", 0.800, "ESCO"),
    ("PostgreSQL", "SQL", "broader_skill", 0.800, "ESCO"),
    ("React", "JavaScript", "requires_skill", 0.760, "ESCO"),
    ("Pandas", "Data Analysis", "related_skill", 0.790, "ESCO"),
    ("Power BI", "Data Analysis", "related_skill", 0.720, "ESCO"),
    ("Machine Learning", "Python", "requires_skill", 0.680, "ESCO"),
    ("Flask", "REST API", "related_skill", 0.710, "ESCO"),
    ("Docker", "Linux", "related_skill", 0.660, "O*NET"),
]

DEMO_USERS: List[Tuple[str, str, str, int]] = [
    ("Demo Admin", "demo.admin@jobmartnepal.org", "admin", 1),
    ("Himalayan Tech HR", "hr@himalayantech.np", "employer", 1),
    ("Everest Cloud Careers", "careers@everestcloud.np", "employer", 1),
    ("Pokhara Digital HR", "jobs@pokharadigital.np", "employer", 1),
    ("Aarav Sharma", "aarav.sharma@example.com", "seeker", 1),
    ("Sita Gurung", "sita.gurung@example.com", "seeker", 1),
]

DEMO_COMPANIES = [
    {
        "owner_email": "hr@himalayantech.np",
        "name": "Himalayan Tech Solutions",
        "description": "Kathmandu-based software engineering studio building web platforms and AI tools for Nepali businesses.",
        "location": "Kathmandu",
        "website": "https://himalayantech.example.com",
        "verified": 1,
    },
    {
        "owner_email": "careers@everestcloud.np",
        "name": "Everest Cloud Labs",
        "description": "Cloud infrastructure, analytics, and SaaS product team operating out of Lalitpur.",
        "location": "Lalitpur",
        "website": "https://everestcloud.example.com",
        "verified": 1,
    },
    {
        "owner_email": "jobs@pokharadigital.np",
        "name": "Pokhara Digital Studio",
        "description": "Creative web agency in Pokhara focused on tourism platforms, e-commerce, and digital growth.",
        "location": "Pokhara",
        "website": "https://pokharadigital.example.com",
        "verified": 0,
    },
]

DEMO_CANDIDATES = [
    {
        "email": "aarav.sharma@example.com",
        "headline": "Python & Flask Backend Developer",
        "education": "Bachelors",
        "experience_years": 3,
        "location": "Kathmandu",
        "preferences": {
            "job_types": ["Full-time", "Remote"],
            "min_salary_npr": 70000,
            "remote_preferred": True,
        },
        "skills": [
            ("Python", "Advanced"),
            ("Flask", "Advanced"),
            ("MySQL", "Intermediate"),
            ("JavaScript", "Intermediate"),
            ("REST API", "Advanced"),
            ("Git", "Advanced"),
            ("Docker", "Beginner"),
        ],
    },
    {
        "email": "sita.gurung@example.com",
        "headline": "Data Analyst & BI Specialist",
        "education": "Bachelors",
        "experience_years": 2,
        "location": "Pokhara",
        "preferences": {
            "job_types": ["Full-time", "Contract", "Remote"],
            "min_salary_npr": 55000,
            "remote_preferred": True,
        },
        "skills": [
            ("SQL", "Advanced"),
            ("Python", "Intermediate"),
            ("Pandas", "Intermediate"),
            ("Data Analysis", "Advanced"),
            ("Power BI", "Intermediate"),
            ("Communication", "Advanced"),
        ],
    },
]

DEMO_JOBS = [
    {
        "company_name": "Himalayan Tech Solutions",
        "title": "Backend Python Developer (Flask)",
        "description": (
            "Join our core engineering team building scalable web platforms and AI-powered matching APIs for Nepal's growing tech ecosystem.\n\n"
            "Key Responsibilities:\n"
            "- Design, build, and maintain RESTful APIs using Python, Flask, and MySQL.\n"
            "- Optimize SQL queries, indexing, and background data workflows.\n"
            "- Write clean, well-tested code and participate in code reviews.\n"
            "- Collaborate with frontend developers and product leads to ship features reliably.\n\n"
            "What We Offer:\n"
            "- Hybrid flexibility, mentorship from senior engineers, learning budget, and festival bonus."
        ),
        "location": "Kathmandu",
        "type": "Full-time",
        "salary": "Competitive (Negotiable)",
        "salary_min_npr": 0,
        "min_experience": 2,
        "education": "Bachelors",
        "remote_ok": 1,
        "days_until_deadline": 30,
        "required_skills": ["Python", "Flask", "MySQL", "REST API"],
        "nice_skills": ["Docker", "Git", "Linux"],
    },
    {
        "company_name": "Himalayan Tech Solutions",
        "title": "Frontend React Developer",
        "description": (
            "Craft fast, accessible, and responsive web interfaces used by thousands of job seekers and recruiters every day.\n\n"
            "Key Responsibilities:\n"
            "- Build reusable UI components with React, modern JavaScript, HTML5, and CSS3.\n"
            "- Integrate REST APIs and ensure smooth loading, empty, and error states.\n"
            "- Partner with designers to maintain visual consistency and mobile responsiveness.\n"
            "- Profile and improve frontend performance across browsers.\n\n"
            "What We Offer:\n"
            "- Flexible working hours, supportive design-engineering culture, and clear career progression."
        ),
        "location": "Kathmandu",
        "type": "Full-time",
        "salary": "Competitive (Negotiable)",
        "salary_min_npr": 0,
        "min_experience": 1,
        "education": "Bachelors",
        "remote_ok": 1,
        "days_until_deadline": 25,
        "required_skills": ["JavaScript", "React", "HTML", "CSS"],
        "nice_skills": ["Git", "REST API"],
    },
    {
        "company_name": "Himalayan Tech Solutions",
        "title": "Software Engineering Intern",
        "description": (
            "A structured 3-month paid internship for final-year IT/CS students ready to gain real production experience.\n\n"
            "What You Will Do:\n"
            "- Assist engineers in building web features with Python, SQL, and Git.\n"
            "- Write unit tests, debug issues, and learn agile sprint workflows.\n"
            "- Receive weekly feedback and hands-on code review mentorship.\n\n"
            "What We Offer:\n"
            "- Dedicated mentor, internship completion certificate, and potential full-time conversion."
        ),
        "location": "Bhaktapur",
        "type": "Internship",
        "salary": "Negotiable",
        "salary_min_npr": 0,
        "min_experience": 0,
        "education": "Bachelors",
        "remote_ok": 0,
        "days_until_deadline": 21,
        "required_skills": ["Python", "SQL", "Git"],
        "nice_skills": ["HTML", "CSS", "Communication"],
    },
    {
        "company_name": "Everest Cloud Labs",
        "title": "Data Analyst",
        "description": (
            "Turn hiring and marketplace activity into clear business insights that shape product strategy and employer outcomes.\n\n"
            "Key Responsibilities:\n"
            "- Write clean, reliable SQL queries to track funnel metrics and trends.\n"
            "- Clean and analyze datasets using Python and Pandas.\n"
            "- Build interactive Power BI dashboards for leadership and operations teams.\n"
            "- Present actionable findings clearly to non-technical stakeholders.\n\n"
            "What We Offer:\n"
            "- Remote-friendly setup, health insurance, annual learning allowance, and collaborative team culture."
        ),
        "location": "Lalitpur",
        "type": "Full-time",
        "salary": "Competitive (Negotiable)",
        "salary_min_npr": 0,
        "min_experience": 1,
        "education": "Bachelors",
        "remote_ok": 1,
        "days_until_deadline": 35,
        "required_skills": ["SQL", "Data Analysis", "Pandas"],
        "nice_skills": ["Power BI", "Python", "Communication"],
    },
    {
        "company_name": "Everest Cloud Labs",
        "title": "Junior Machine Learning Engineer",
        "description": (
            "Work on applied NLP and recommendation systems that match candidates to the right roles with transparent explanations.\n\n"
            "Key Responsibilities:\n"
            "- Build, benchmark, and improve semantic skill-matching pipelines.\n"
            "- Evaluate ranking quality using precision, recall, and relevance metrics.\n"
            "- Package lightweight inference APIs in Python and integrate them with backend services.\n"
            "- Document experiments clearly and collaborate with product engineers.\n\n"
            "What We Offer:\n"
            "- Research-friendly environment, conference/course support, and modern cloud tooling."
        ),
        "location": "Lalitpur",
        "type": "Full-time",
        "salary": "Competitive (Negotiable)",
        "salary_min_npr": 0,
        "min_experience": 2,
        "education": "Bachelors",
        "remote_ok": 1,
        "days_until_deadline": 40,
        "required_skills": ["Python", "Machine Learning", "SQL"],
        "nice_skills": ["FastAPI", "Docker", "Pandas"],
    },
    {
        "company_name": "Everest Cloud Labs",
        "title": "DevOps & Linux Engineer",
        "description": (
            "Keep our cloud infrastructure fast, secure, and dependable as our platform scales across Nepal and beyond.\n\n"
            "Key Responsibilities:\n"
            "- Manage Linux servers, Docker deployments, TLS certificates, and CI/CD pipelines.\n"
            "- Automate database backups, health monitoring, and incident alerting.\n"
            "- Partner with developers to improve deployment speed and reliability.\n"
            "- Strengthen application security and access controls.\n\n"
            "What We Offer:\n"
            "- Fully remote role, home-office stipend, flexible schedule, and on-call recognition."
        ),
        "location": "Remote",
        "type": "Remote",
        "salary": "Competitive (Negotiable)",
        "salary_min_npr": 0,
        "min_experience": 3,
        "education": "Bachelors",
        "remote_ok": 1,
        "days_until_deadline": 28,
        "required_skills": ["Linux", "Docker", "Git"],
        "nice_skills": ["MySQL", "PostgreSQL", "Python"],
    },
    {
        "company_name": "Pokhara Digital Studio",
        "title": "Django Web Developer",
        "description": (
            "Deliver modern tourism booking platforms and e-commerce web apps for local and international clients.\n\n"
            "Key Responsibilities:\n"
            "- Develop maintainable backend features using Django and PostgreSQL.\n"
            "- Build clean REST APIs and third-party payment or notification integrations.\n"
            "- Collaborate with UI designers and QA testers during client delivery sprints.\n\n"
            "What We Offer:\n"
            "- Flexible contract schedule, remote collaboration, and diverse portfolio projects."
        ),
        "location": "Pokhara",
        "type": "Contract",
        "salary": "Negotiable",
        "salary_min_npr": 0,
        "min_experience": 1,
        "education": "Bachelors",
        "remote_ok": 1,
        "days_until_deadline": 20,
        "required_skills": ["Python", "Django", "PostgreSQL"],
        "nice_skills": ["REST API", "HTML", "CSS"],
    },
    {
        "company_name": "Pokhara Digital Studio",
        "title": "Part-time Technical Support & QA",
        "description": (
            "Help ensure every website we launch is polished, reliable, and easy to use across desktop and mobile.\n\n"
            "Key Responsibilities:\n"
            "- Run functional and cross-browser QA checks before releases.\n"
            "- Write clear, reproducible bug reports for the development team.\n"
            "- Support clients with straightforward onboarding and content updates.\n\n"
            "What We Offer:\n"
            "- Flexible part-time hours ideal for students, remote option, and friendly team environment."
        ),
        "location": "Pokhara",
        "type": "Part-time",
        "salary": "Negotiable",
        "salary_min_npr": 0,
        "min_experience": 0,
        "education": "+2 / Intermediate",
        "remote_ok": 1,
        "days_until_deadline": 18,
        "required_skills": ["Communication", "HTML", "CSS"],
        "nice_skills": ["Git", "SQL"],
    },
]


def _connect(use_tidb: bool = False):
    if use_tidb:
        host = os.environ.get("TIDB_HOST", "")
        port = int(os.environ.get("TIDB_PORT", "4000"))
        user = os.environ.get("TIDB_USER", "")
        password = os.environ.get("TIDB_PASSWORD", "")
        database = os.environ.get("TIDB_DB", "flask_crud")
        ca_path = os.environ.get("TIDB_CA_PATH", "")
    else:
        host = os.environ.get("DB_HOST") or os.environ.get("MYSQL_HOST", "localhost")
        port = int(os.environ.get("DB_PORT") or os.environ.get("MYSQL_PORT", "3306"))
        user = os.environ.get("DB_USER") or os.environ.get("MYSQL_USER", "root")
        password = os.environ.get("DB_PASSWORD") or os.environ.get("MYSQL_PASSWORD", "")
        database = os.environ.get("DB_NAME") or os.environ.get("MYSQL_DATABASE", "flask_crud")
        ca_path = os.environ.get("DB_SSL_CA", "")

    conn_args = dict(
        host=host,
        port=port,
        user=user,
        password=password,
        database=database,
        charset="utf8mb4",
        cursorclass=DictCursor,
        autocommit=False,
    )
    if ca_path and os.path.exists(ca_path):
        conn_args["ssl"] = {"ca": ca_path}
    elif use_tidb:
        try:
            import certifi

            conn_args["ssl"] = {"ca": certifi.where()}
        except ImportError:
            conn_args["ssl"] = {}

    try:
        return pymysql.connect(**conn_args), database
    except pymysql.MySQLError as exc:
        is_root_login_denied = (
            not use_tidb
            and exc.args
            and exc.args[0] == 1045
            and host in {"localhost", "127.0.0.1"}
            and user == "root"
            and password
        )
        if not is_root_login_denied:
            raise
        conn_args["password"] = ""
        return pymysql.connect(**conn_args), database


def seed(cursor) -> Dict[str, int]:
    counts: Dict[str, int] = {
        "skills": 0,
        "skill_taxonomy": 0,
        "users": 0,
        "companies": 0,
        "candidate_profiles": 0,
        "candidate_skills": 0,
        "jobs": 0,
        "applications": 0,
        "saved_jobs": 0,
        "notifications": 0,
        "evaluation_pairs": 0,
        "admin_alerts": 0,
        "job_reports": 0,
        "audit_logs": 0,
    }

    # 1. Skills
    for name, category, code in SKILLS:
        cursor.execute(
            """
            INSERT INTO skills (name, category, taxonomy_code)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE
                name = VALUES(name),
                category = VALUES(category),
                taxonomy_code = IF(taxonomy_code = '', VALUES(taxonomy_code), taxonomy_code)
            """,
            (name, category, code),
        )
        counts["skills"] += cursor.rowcount > 0

    cursor.execute("SELECT id, name FROM skills")
    skill_ids = {row["name"]: int(row["id"]) for row in cursor.fetchall()}

    # 2. Skill taxonomy
    for src, tgt, rel, weight, std in TAXONOMY_RELATIONS:
        cursor.execute(
            """
            INSERT INTO skill_taxonomy
                (source_skill, target_skill, relation_type, similarity_weight, source_standard)
            VALUES (%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                relation_type = VALUES(relation_type),
                similarity_weight = VALUES(similarity_weight)
            """,
            (src, tgt, rel, weight, std),
        )
        counts["skill_taxonomy"] += cursor.rowcount > 0

    # 3. Demo users
    pw_hash = generate_password_hash(DEMO_PASSWORD)
    for name, email, role, verified in DEMO_USERS:
        cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
        if not cursor.fetchone():
            cursor.execute(
                """
                INSERT INTO users (name, email, password_hash, role, verified, active)
                VALUES (%s, %s, %s, %s, %s, 1)
                """,
                (name, email, pw_hash, role, verified),
            )
            counts["users"] += 1

    cursor.execute("SELECT id, email FROM users")
    user_ids = {row["email"]: int(row["id"]) for row in cursor.fetchall()}

    # 4. Demo companies
    company_ids: Dict[str, int] = {}
    for company in DEMO_COMPANIES:
        owner_id = user_ids[company["owner_email"]]
        cursor.execute("SELECT id FROM companies WHERE owner_id = %s", (owner_id,))
        existing = cursor.fetchone()
        if existing:
            company_ids[company["name"]] = int(existing["id"])
        else:
            cursor.execute(
                """
                INSERT INTO companies (owner_id, name, description, location, website, verified)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    owner_id,
                    company["name"],
                    company["description"],
                    company["location"],
                    company["website"],
                    company["verified"],
                ),
            )
            company_ids[company["name"]] = int(cursor.lastrowid)
            counts["companies"] += 1

    # 5. Demo candidate profiles & skills
    for cand in DEMO_CANDIDATES:
        uid = user_ids[cand["email"]]
        cursor.execute("SELECT user_id FROM candidate_profiles WHERE user_id = %s", (uid,))
        if not cursor.fetchone():
            cursor.execute(
                """
                INSERT INTO candidate_profiles
                    (user_id, headline, education, experience_years, location, preferences_json)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    uid,
                    cand["headline"],
                    cand["education"],
                    cand["experience_years"],
                    cand["location"],
                    json.dumps(cand["preferences"]),
                ),
            )
            counts["candidate_profiles"] += 1

        for skill_name, level in cand["skills"]:
            sid = skill_ids[skill_name]
            cursor.execute(
                """
                INSERT IGNORE INTO candidate_skills (user_id, skill_id, level)
                VALUES (%s, %s, %s)
                """,
                (uid, sid, level),
            )
            counts["candidate_skills"] += cursor.rowcount

    # 6. Demo jobs & job_skills
    job_ids: Dict[str, int] = {}
    today = date.today()
    for job in DEMO_JOBS:
        cid = company_ids[job["company_name"]]
        cursor.execute(
            "SELECT id FROM jobs WHERE company_id = %s AND title = %s",
            (cid, job["title"]),
        )
        existing = cursor.fetchone()
        if existing:
            job_id = int(existing["id"])
        else:
            deadline = (today + timedelta(days=job["days_until_deadline"])).isoformat()
            cursor.execute(
                """
                INSERT INTO jobs
                    (company_id, title, description, location, type, salary, salary_min_npr,
                     min_experience, education, remote_ok, status, deadline)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'open', %s)
                """,
                (
                    cid,
                    job["title"],
                    job["description"],
                    job["location"],
                    job["type"],
                    job["salary"],
                    job["salary_min_npr"],
                    job["min_experience"],
                    job["education"],
                    job["remote_ok"],
                    deadline,
                ),
            )
            job_id = int(cursor.lastrowid)
            counts["jobs"] += 1

        job_ids[job["title"]] = job_id
        for skill_name in job["required_skills"]:
            cursor.execute(
                "INSERT IGNORE INTO job_skills (job_id, skill_id, required) VALUES (%s, %s, 1)",
                (job_id, skill_ids[skill_name]),
            )
        for skill_name in job["nice_skills"]:
            cursor.execute(
                "INSERT IGNORE INTO job_skills (job_id, skill_id, required) VALUES (%s, %s, 0)",
                (job_id, skill_ids[skill_name]),
            )

    # 7. Demo applications
    aarav_id = user_ids["aarav.sharma@example.com"]
    sita_id = user_ids["sita.gurung@example.com"]
    interview_day = (today + timedelta(days=5)).isoformat()
    sample_apps = [
        (
            job_ids["Backend Python Developer (Flask)"],
            aarav_id,
            "Interview",
            "I have 3 years of experience building Flask APIs with MySQL and deploying production services.",
            interview_day,
            "11:00",
            "Online",
            None,
            "https://meet.example.com/jobmart-backend-interview",
            "Please join 5 minutes early with a brief walkthrough of one Flask project.",
        ),
        (
            job_ids["Django Web Developer"],
            aarav_id,
            "Shortlisted",
            "Strong Python backend background with REST APIs and relational database design.",
            None,
            None,
            None,
            None,
            None,
            None,
        ),
        (
            job_ids["Data Analyst"],
            sita_id,
            "Applied",
            "Experienced with SQL reporting, Pandas data cleaning, and Power BI dashboards.",
            None,
            None,
            None,
            None,
            None,
            None,
        ),
    ]
    for app_row in sample_apps:
        cursor.execute(
            "SELECT id FROM applications WHERE job_id = %s AND user_id = %s",
            (app_row[0], app_row[1]),
        )
        if not cursor.fetchone():
            cursor.execute(
                """
                INSERT INTO applications
                    (job_id, user_id, status, cover_note, interview_date, interview_time,
                     interview_type, interview_location, meeting_link, interview_instructions)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                app_row,
            )
            counts["applications"] += 1

    # 8. Saved jobs
    for uid, title in [
        (aarav_id, "Junior Machine Learning Engineer"),
        (sita_id, "Software Engineering Intern"),
    ]:
        cursor.execute(
            "INSERT IGNORE INTO saved_jobs (user_id, job_id) VALUES (%s, %s)",
            (uid, job_ids[title]),
        )
        counts["saved_jobs"] += cursor.rowcount

    # 9. Notifications
    sample_notifs = [
        (aarav_id, "Interview scheduled for Backend Python Developer (Flask).", "/seeker/applications"),
        (aarav_id, "Your application for Django Web Developer has been shortlisted.", "/seeker/applications"),
        (sita_id, "Welcome to JobMart Nepal! Explore Data Analyst roles matching your skills.", "/jobs"),
    ]
    for uid, msg, link in sample_notifs:
        cursor.execute(
            "SELECT id FROM notifications WHERE user_id = %s AND message = %s",
            (uid, msg),
        )
        if not cursor.fetchone():
            cursor.execute(
                "INSERT INTO notifications (user_id, message, link, is_read) VALUES (%s, %s, %s, 0)",
                (uid, msg, link),
            )
            counts["notifications"] += 1

    # 10. Evaluation pairs for AI matching ablation report
    eval_pairs = [
        (job_ids["Backend Python Developer (Flask)"], aarav_id, 2),
        (job_ids["Django Web Developer"], aarav_id, 1),
        (job_ids["Data Analyst"], aarav_id, 0),
        (job_ids["Data Analyst"], sita_id, 2),
        (job_ids["Junior Machine Learning Engineer"], sita_id, 1),
        (job_ids["DevOps & Linux Engineer"], sita_id, 0),
    ]
    for jid, uid, label in eval_pairs:
        cursor.execute(
            """
            INSERT IGNORE INTO evaluation_pairs (job_id, candidate_user_id, relevance_label)
            VALUES (%s, %s, %s)
            """,
            (jid, uid, label),
        )
        counts["evaluation_pairs"] += cursor.rowcount

    # 11. Admin alerts (dedupe_key prevents duplicates on repeat runs)
    alerts = [
        (
            "Company awaiting verification",
            "Pokhara Digital Studio has registered and is awaiting admin verification.",
            "company",
            "medium",
            "/admin/moderation",
            "seed:verify-pokhara-digital",
        ),
        (
            "Demo dataset loaded",
            "Sample Nepal jobs, skills, taxonomy relations, and applications are ready for review.",
            "system",
            "low",
            "/admin",
            "seed:demo-dataset-v1",
        ),
    ]
    for title, message, category, priority, link, dedupe_key in alerts:
        cursor.execute(
            """
            INSERT INTO admin_alerts (title, message, category, priority, link, dedupe_key)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE id = id
            """,
            (title, message, category, priority, link, dedupe_key),
        )
        counts["admin_alerts"] += cursor.rowcount == 1

    # 12. Sample job report (pending admin review)
    pokhara_owner_id = user_ids["jobs@pokharadigital.np"]
    qa_job_id = job_ids["Part-time Technical Support & QA"]
    cursor.execute(
        "SELECT id FROM job_reports WHERE job_id = %s AND reporter_id = %s",
        (qa_job_id, sita_id),
    )
    if not cursor.fetchone():
        cursor.execute(
            """
            INSERT INTO job_reports
                (job_id, employer_id, reporter_id, reason, description, status)
            VALUES (%s, %s, %s, %s, %s, 'pending')
            """,
            (
                qa_job_id,
                pokhara_owner_id,
                sita_id,
                "Misleading salary or job description",
                "Sample seeded report: please verify whether the listed salary is monthly or hourly.",
            ),
        )
        counts["job_reports"] += 1

    # 13. Audit log entry
    admin_id = user_ids["demo.admin@jobmartnepal.org"]
    cursor.execute(
        "SELECT id FROM audit_logs WHERE action = 'seed_demo_data' AND target = 'flask_crud'",
    )
    if not cursor.fetchone():
        cursor.execute(
            """
            INSERT INTO audit_logs (actor_id, action, target, details)
            VALUES (%s, 'seed_demo_data', 'flask_crud', 'Loaded initial Nepal demo dataset')
            """,
            (admin_id,),
        )
        counts["audit_logs"] += 1

    return counts


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Seed JobMart Nepal with safe demo data.")
    parser.add_argument("--tidb", action="store_true", help="Use TIDB_* env vars instead of DB_*.")
    args = parser.parse_args(argv)

    conn, db_name = _connect(use_tidb=args.tidb)
    try:
        with conn.cursor() as cursor:
            counts = seed(cursor)
        conn.commit()
        print(f"[SEEDED] Database: {db_name}")
        for table, added in counts.items():
            print(f"  - {table}: +{added} inserted")
        print(f"\nDemo account password for all seeded users: {DEMO_PASSWORD}")
        print("  Admin:    demo.admin@jobmartnepal.org")
        print("  Employer: hr@himalayantech.np | careers@everestcloud.np | jobs@pokharadigital.np")
        print("  Seeker:   aarav.sharma@example.com | sita.gurung@example.com")
        return 0
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
