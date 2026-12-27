"""Pytest fixtures and in-memory Database test double for Stories 1–18."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple


class FakeDatabase:
    """In-memory relational test double matching app.database.Database's API.

    Used by pytest integration tests and behave BDD scenarios so tests execute
    repeatably without requiring an external MySQL server running.
    """

    def __init__(self) -> None:
        self._seq: Dict[str, int] = {
            "users": 0,
            "tokens": 0,
            "companies": 0,
            "skills": 0,
            "jobs": 0,
            "applications": 0,
            "application_status_history": 0,
            "notifications": 0,
            "saved_jobs": 0,
            "job_reports": 0,
            "admin_alerts": 0,
            "audit_logs": 0,
        }
        self.users: List[Dict[str, Any]] = []
        self.tokens: List[Dict[str, Any]] = []
        self.candidate_profiles: Dict[int, Dict[str, Any]] = {}
        self.companies: List[Dict[str, Any]] = []
        self.skills: List[Dict[str, Any]] = []
        self.candidate_skills: List[Dict[str, Any]] = []
        self.jobs: List[Dict[str, Any]] = []
        self.job_skills: List[Dict[str, Any]] = []
        self.applications: List[Dict[str, Any]] = []
        self.application_status_history: List[Dict[str, Any]] = []
        self.notifications: List[Dict[str, Any]] = []
        self.saved_jobs: List[Dict[str, Any]] = []
        self.skill_taxonomy: List[Dict[str, Any]] = []
        self.job_reports: List[Dict[str, Any]] = []
        self.admin_alerts: List[Dict[str, Any]] = []
        self.audit_logs: List[Dict[str, Any]] = []

    def _next_id(self, table: str) -> int:
        self._seq[table] += 1
        return self._seq[table]

    def fetch_one(self, query: str, params: Tuple[Any, ...] = ()) -> Optional[Dict[str, Any]]:
        rows = self.fetch_all(query, params)
        return dict(rows[0]) if rows else None

    def fetch_all(self, query: str, params: Tuple[Any, ...] = ()) -> List[Dict[str, Any]]:
        q = " ".join(query.split())

        if "SELECT COUNT(*) AS total FROM audit_logs l LEFT JOIN users u ON u.id = l.actor_id" in q:
            param_index = 0
            user_filter = None
            date_filter = None
            if "u.email LIKE %s" in q:
                user_filter = params[param_index].strip("%").lower()
                param_index += 1
            if "DATE(l.created_at) = %s" in q:
                date_filter = str(params[param_index])
            count = 0
            for log in self.audit_logs:
                actor = next((u for u in self.users if u["id"] == log["actor_id"]), None)
                email = actor["email"] if actor else None
                if user_filter and (not email or user_filter not in email.lower()):
                    continue
                created_at = log.get("created_at")
                if date_filter and (not created_at or str(created_at)[:10] != date_filter):
                    continue
                count += 1
            return [{"total": count}]
        if "FROM audit_logs l LEFT JOIN users u ON u.id = l.actor_id" in q:
            rows = []
            param_index = 0
            user_filter = None
            date_filter = None
            if "u.email LIKE %s" in q:
                user_filter = params[param_index].strip("%").lower()
                param_index += 1
            if "DATE(l.created_at) = %s" in q:
                date_filter = str(params[param_index])
                param_index += 1
            for log in self.audit_logs:
                actor = next((u for u in self.users if u["id"] == log["actor_id"]), None)
                email = actor["email"] if actor else None
                if user_filter and (not email or user_filter not in email.lower()):
                    continue
                created_at = log.get("created_at")
                if not created_at:
                    continue
                if date_filter and str(created_at)[:10] != date_filter:
                    continue
                rows.append({
                    **log,
                    "actor_email": email,
                })
            rows.sort(key=lambda row: (row["created_at"], row["id"]), reverse=True)
            if "LIMIT %s" in q:
                rows = rows[:int(params[-1])]
            return rows
        if "SELECT COUNT(*) AS total FROM audit_logs" in q:
            return [{"total": len(self.audit_logs)}]
        if "SELECT id, name, email, role, verified, active FROM users WHERE id = %s" in q:
            return [u for u in self.users if u["id"] == params[0]]
        if "SELECT id, name, email, password_hash, role, verified, active, created_at FROM users WHERE email = %s" in q:
            return [u for u in self.users if u["email"] == params[0]]
        if "SELECT id, name, email, password_hash, role, verified, active, created_at FROM users WHERE id = %s" in q:
            return [u for u in self.users if u["id"] == params[0]]
        if "SELECT id FROM users WHERE role = %s AND active = %s AND verified = %s" in q:
            role, active, verified = params
            return [
                {"id": u["id"]}
                for u in self.users
                if u["role"] == role and u["active"] == active and u["verified"] == verified
            ]
        if "FROM tokens WHERE purpose = %s AND token_hash = %s AND used_at IS NULL" in q:
            purpose, thash, now_str = params
            return [
                t for t in reversed(self.tokens)
                if t["purpose"] == purpose and t["token_hash"] == thash
                and t["used_at"] is None and t["expires_at"] >= now_str
            ][:1]
        if "FROM users u LEFT JOIN candidate_profiles cp ON cp.user_id = u.id WHERE u.id = %s" in q:
            uid = params[0]
            user = next((u for u in self.users if u["id"] == uid), None)
            if not user:
                return []
            cp = self.candidate_profiles.get(uid, {})
            return [{
                "user_id": uid,
                "name": user["name"],
                "email": user["email"],
                "headline": cp.get("headline", ""),
                "education": cp.get("education", "Bachelors"),
                "experience_years": cp.get("experience_years", 0),
                "location": cp.get("location", "Kathmandu"),
                "preferences_json": cp.get("preferences_json", "{}"),
                "cv_filename": cp.get("cv_filename"),
                "cv_path": cp.get("cv_path"),
                "updated_at": cp.get("updated_at"),
            }]
        if "SELECT user_id FROM candidate_profiles WHERE user_id = %s" in q:
            return [{"user_id": params[0]}] if params[0] in self.candidate_profiles else []
        if "FROM candidate_skills cs JOIN skills s ON s.id = cs.skill_id WHERE cs.user_id = %s" in q:
            uid = params[0]
            out = []
            for cs in self.candidate_skills:
                if cs["user_id"] == uid:
                    sk = next((s for s in self.skills if s["id"] == cs["skill_id"]), None)
                    if sk:
                        out.append({**sk, "level": cs["level"]})
            return sorted(out, key=lambda x: x["name"])
        if "SELECT id FROM skills WHERE LOWER(name) = LOWER(%s)" in q:
            target = params[0].lower()
            return [{"id": s["id"]} for s in self.skills if s["name"].lower() == target]
        if "SELECT skill_id FROM candidate_skills WHERE user_id = %s AND skill_id = %s" in q:
            return [cs for cs in self.candidate_skills if cs["user_id"] == params[0] and cs["skill_id"] == params[1]]
        if "FROM companies WHERE owner_id = %s" in q:
            return [c for c in self.companies if c["owner_id"] == params[0]]
        if "FROM companies WHERE id = %s" in q:
            return [c for c in self.companies if c["id"] == params[0]]
        if "FROM job_skills js JOIN skills s ON s.id = js.skill_id WHERE js.job_id = %s" in q:
            jid = params[0]
            out = []
            for js in self.job_skills:
                if js["job_id"] == jid:
                    sk = next((s for s in self.skills if s["id"] == js["skill_id"]), None)
                    if sk:
                        out.append({**sk, "required": js["required"]})
            return out
        if "SELECT id FROM notifications WHERE user_id = %s AND link = %s" in q:
            user_id, link = params
            return [
                {"id": notification["id"]}
                for notification in self.notifications
                if notification["user_id"] == user_id and notification["link"] == link
            ][:1]
        if "FROM notifications WHERE user_id = %s" in q:
            return sorted(
                (notification for notification in self.notifications if notification["user_id"] == params[0]),
                key=lambda notification: (notification["created_at"], notification["id"]),
                reverse=True,
            )
        if "FROM saved_jobs WHERE user_id = %s" in q:
            return [
                {"job_id": item["job_id"]}
                for item in self.saved_jobs
                if item["user_id"] == params[0]
            ]
        if "FROM saved_jobs sj JOIN jobs j ON j.id = sj.job_id" in q:
            rows = []
            for item in self.saved_jobs:
                if item["user_id"] != params[0]:
                    continue
                job = next((job for job in self.jobs if job["id"] == item["job_id"]), None)
                company = next(
                    (company for company in self.companies if job and company["id"] == job["company_id"]),
                    {},
                )
                if job:
                    rows.append({**job, "company_name": company.get("name", "")})
            return sorted(
                rows,
                key=lambda job: next(
                    (item["created_at"] for item in self.saved_jobs if item["job_id"] == job["id"]),
                    "",
                ),
                reverse=True,
            )
        if "FROM skill_taxonomy" in q:
            return list(self.skill_taxonomy)
        if "FROM jobs j JOIN companies c ON c.id = j.company_id WHERE j.id = %s" in q:
            jid = params[0]
            j = next((x for x in self.jobs if x["id"] == jid), None)
            if not j:
                return []
            c = next((x for x in self.companies if x["id"] == j["company_id"]), {})
            return [{
                **j,
                "company_name": c.get("name", ""),
                "company_description": c.get("description", ""),
                "company_location": c.get("location", ""),
                "company_website": c.get("website", ""),
                "company_industry": c.get("industry", ""),
                "company_size": c.get("company_size", ""),
                "employer_user_id": c.get("owner_id"),
                "employer_id": c.get("owner_id"),
            }]
        
        # Employer dashboard statistics
        if (
            "FROM jobs j" in q
            and "LEFT JOIN applications a ON a.job_id = j.id" in q
            and "WHERE j.company_id = %s" in q
        ):
            company_id = params[0]

            company_jobs = [
                j for j in self.jobs
                if j["company_id"] == company_id
            ]

            job_ids = {j["id"] for j in company_jobs}

            applications = [
                a for a in self.applications
                if a["job_id"] in job_ids
            ]

            return [{
                "total_jobs": len(company_jobs),
                "open_jobs": sum(
                    1 for j in company_jobs if j["status"] == "open"
                ),
                "total_applicants": len(applications),
                "shortlisted_count": sum(
                    1 for a in applications if a["status"] == "Shortlisted"
                ),
                "interview_count": sum(
                    1 for a in applications if a["status"] == "Interview"
                ),
                "applied_count": sum(
                    1 for a in applications if a["status"] == "Applied"
                ),
                "under_review_count": sum(
                    1 for a in applications if a["status"] == "Under Review"
                ),
                "offered_count": sum(
                    1 for a in applications if a["status"] == "Offered"
                ),
                "rejected_count": sum(
                    1 for a in applications if a["status"] == "Rejected"
                ),
            }]

        if "FROM jobs j WHERE j.company_id = %s" in q:
            cid = params[0]
            rows = []
            for j in reversed(self.jobs):
                if j["company_id"] == cid:
                    cnt = sum(1 for a in self.applications if a["job_id"] == j["id"])
                    rows.append({**j, "applicant_count": cnt})
            return rows
        
        if (
            "FROM jobs j JOIN companies c ON c.id = j.company_id WHERE j.status = 'open'" in q
            and "LIMIT %s" in q
            and "OFFSET %s" not in q
        ):
            rows = []
            for j in reversed(self.jobs):
                if j["status"] == "open":
                    c = next((x for x in self.companies if x["id"] == j["company_id"]), {})
                    rows.append({**j, "company_name": c.get("name", ""), "company_location": c.get("location", "")})
            return rows[: params[-1]]
        if "SELECT COUNT(*) AS total FROM jobs j JOIN companies c ON c.id = j.company_id WHERE" in q:
            filtered = self._filter_jobs(q, params)
            return [{"total": len(filtered)}]
        if "SELECT j.*, c.name AS company_name, c.location AS company_location FROM jobs j JOIN companies c ON c.id = j.company_id WHERE" in q:
            rows = self._filter_jobs(q, params)
            if "ORDER BY j.salary_min_npr DESC" in q:
                rows.sort(key=lambda job: job.get("salary_min_npr", 0), reverse=True)
            elif "ORDER BY j.min_experience ASC" in q:
                rows.sort(key=lambda job: job.get("min_experience", 0))
            elif "ORDER BY j.title ASC" in q:
                rows.sort(key=lambda job: job.get("title", "").lower())
            if "LIMIT %s OFFSET %s" in q:
                limit, offset = params[-2:]
                rows = rows[int(offset):int(offset) + int(limit)]
            return rows
        if "FROM applications WHERE job_id = %s AND user_id = %s" in q:
            return [a for a in self.applications if a["job_id"] == params[0] and a["user_id"] == params[1]]
        if "WHERE c.owner_id = %s ORDER BY a.created_at DESC, a.id DESC LIMIT %s" in q:
            employer_id, limit = params
            rows = []
            for application in self.applications:
                job = next((item for item in self.jobs if item["id"] == application["job_id"]), None)
                company = next(
                    (item for item in self.companies if job and item["id"] == job["company_id"]),
                    None,
                )
                candidate = next(
                    (item for item in self.users if item["id"] == application["user_id"]),
                    None,
                )
                if company and company["owner_id"] == employer_id and candidate:
                    rows.append({
                        "id": application["id"],
                        "job_id": application["job_id"],
                        "status": application["status"],
                        "created_at": application["created_at"],
                        "job_title": job["title"],
                        "candidate_name": candidate["name"],
                    })
            rows.sort(key=lambda row: (row["created_at"], row["id"]), reverse=True)
            return rows[:int(limit)]
        if "SELECT status FROM applications WHERE id = %s" in q:
            application = next((a for a in self.applications if a["id"] == params[0]), None)
            return [{"status": application["status"]}] if application else []
        if "FROM application_status_history WHERE application_id = %s" in q:
            history = [
                row for row in self.application_status_history
                if row["application_id"] == params[0]
            ]
            return sorted(history, key=lambda row: (row["changed_at"], row["id"]))
        if "FROM applications a JOIN jobs j ON j.id = a.job_id" in q and "WHERE a.id = %s" in q:
            a = next((x for x in self.applications if x["id"] == params[0]), None)
            if not a:
                return []
            j = next((x for x in self.jobs if x["id"] == a["job_id"]), {})
            c = next((x for x in self.companies if x["id"] == j.get("company_id")), {})
            u = next((x for x in self.users if x["id"] == a["user_id"]), {})
            return [{
                **a,
                "job_title": j.get("title", ""),
                "company_id": j.get("company_id"),
                "employer_user_id": c.get("owner_id"),
                "company_name": c.get("name", ""),
                "candidate_name": u.get("name", ""),
                "candidate_email": u.get("email", ""),
            }]
        if "FROM applications a JOIN jobs j ON j.id = a.job_id" in q and "WHERE a.user_id = %s" in q:
            out = []
            for a in reversed(self.applications):
                if a["user_id"] == params[0]:
                    j = next((x for x in self.jobs if x["id"] == a["job_id"]), {})
                    c = next((x for x in self.companies if x["id"] == j.get("company_id")), {})
                    out.append({
                        **a,
                        "job_title": j.get("title", ""),
                        "job_location": j.get("location", ""),
                        "job_type": j.get("type", ""),
                        "job_status": j.get("status", ""),
                        "company_name": c.get("name", ""),
                    })
            return out
        if "FROM applications a JOIN users u ON u.id = a.user_id" in q and "WHERE a.job_id = %s" in q:
            jid = params[0]
            out = []
            for a in self.applications:
                if a["job_id"] == jid:
                    u = next((x for x in self.users if x["id"] == a["user_id"]), {})
                    cp = self.candidate_profiles.get(a["user_id"], {})
                    out.append({
                        **a,
                        "candidate_name": u.get("name", ""),
                        "candidate_email": u.get("email", ""),
                        "headline": cp.get("headline", ""),
                        "education": cp.get("education", "Bachelors"),
                        "experience_years": cp.get("experience_years", 0),
                        "location": cp.get("location", "Kathmandu"),
                        "cv_filename": cp.get("cv_filename"),
                        "cv_path": cp.get("cv_path"),
                        "preferences_json": cp.get("preferences_json", "{}"),
                    })
            return out
        if "SELECT a.id FROM applications a JOIN jobs j ON j.id = a.job_id JOIN companies c ON c.id = j.company_id WHERE c.owner_id = %s AND a.user_id = %s" in q:
            emp_id, cand_id = params
            for a in self.applications:
                if a["user_id"] == cand_id:
                    j = next((x for x in self.jobs if x["id"] == a["job_id"]), None)
                    c = next((x for x in self.companies if j and x["id"] == j["company_id"]), None)
                    if c and c["owner_id"] == emp_id:
                        return [{"id": a["id"]}]
            return []
        if "SELECT j.id, j.title, c.owner_id AS employer_id FROM jobs j" in q:
            jid = params[0]
            job = next((j for j in self.jobs if j["id"] == jid), None)
            if not job:
                return []
            company = next((c for c in self.companies if c["id"] == job["company_id"]), {})
            return [{"id": jid, "title": job["title"], "employer_id": company.get("owner_id")}]
        if "SELECT id, status FROM job_reports WHERE job_id = %s" in q:
            jid, reporter_id = params
            row = next((
                r for r in self.job_reports
                if r["job_id"] == jid and r["reporter_id"] == reporter_id
                and r["status"] in ("pending", "investigating")
            ), None)
            return [dict(row)] if row else []
        if "SELECT id, status, reason, created_at FROM job_reports WHERE job_id = %s" in q:
            jid, reporter_id = params
            row = next((
                r for r in reversed(self.job_reports)
                if r["job_id"] == jid and r["reporter_id"] == reporter_id
            ), None)
            return [dict(row)] if row else []
        if "FROM job_reports jr JOIN jobs j" in q:
            rows = []
            for r in reversed(self.job_reports):
                job = next((j for j in self.jobs if j["id"] == r["job_id"]), {})
                company = next((c for c in self.companies if c["id"] == job.get("company_id")), {})
                reporter = next((u for u in self.users if u["id"] == r["reporter_id"]), {})
                employer = next((u for u in self.users if u["id"] == r["employer_id"]), {})
                row = {
                    **r,
                    "job_title": job.get("title", ""),
                    "job_status": job.get("status", ""),
                    "job_location": job.get("location", ""),
                    "job_description": job.get("description", ""),
                    "company_id": company.get("id"),
                    "company_name": company.get("name", ""),
                    "company_website": company.get("website", ""),
                    "company_verified": company.get("verified", 0),
                    "reporter_name": reporter.get("name", ""),
                    "reporter_email": reporter.get("email", ""),
                    "employer_name": employer.get("name", ""),
                    "employer_email": employer.get("email", ""),
                    "reviewer_name": "",
                    "reviewer_email": "",
                }
                reviewer_id = r.get("reviewed_by")
                if reviewer_id:
                    reviewer = next((u for u in self.users if u["id"] == reviewer_id), {})
                    row["reviewer_name"] = reviewer.get("name", "")
                    row["reviewer_email"] = reviewer.get("email", "")
                rows.append(row)
            if "COUNT(*) AS n" in q:
                return [{"n": len(rows)}]
            if "COUNT(*) AS total" in q:
                return [{
                    "total": len(self.job_reports),
                    "pending": sum(r["status"] == "pending" for r in self.job_reports),
                    "investigating": sum(r["status"] == "investigating" for r in self.job_reports),
                    "resolved": sum(r["status"] == "resolved" for r in self.job_reports),
                    "dismissed": sum(r["status"] == "dismissed" for r in self.job_reports),
                }]
            status = reason = search = ""
            if params:
                for value in params:
                    if value in ("pending", "investigating", "resolved", "dismissed"):
                        status = value
                    elif value in (
                        "Fake or misleading job",
                        "Fake employer or company",
                        "Employer requesting payment or registration fees",
                        "Scam or fraudulent activity",
                        "Misleading salary or job description",
                        "Discriminatory or inappropriate content",
                        "Other",
                    ):
                        reason = value
            if status:
                rows = [r for r in rows if r["status"] == status]
            if reason:
                rows = [r for r in rows if r["reason"] == reason]
            if "WHERE jr.id = %s" in q:
                rid = params[0]
                return [r for r in rows if r["id"] == rid][:1]
            if "LIMIT %s OFFSET %s" in q:
                limit, offset = params[-2:]
                return rows[int(offset):int(offset) + int(limit)]
            return rows
        if "SELECT COUNT(*) AS n FROM admin_alerts" in q:
            return [{"n": len(self.admin_alerts)}]
        if "SELECT id, title, message, category, priority, link, is_read, created_at FROM admin_alerts" in q:
            rows = list(reversed(self.admin_alerts))
            if "WHERE id = %s" in q:
                return [r for r in rows if r["id"] == params[0]][:1]
            if "LIMIT %s OFFSET %s" in q:
                limit, offset = params[-2:]
                return rows[int(offset):int(offset) + int(limit)]
            return rows
        if "SELECT COUNT(*) AS n FROM job_reports" in q:
            return [{"n": len(self.job_reports)}]
        if "SELECT COUNT(*) AS total" in q and "FROM job_reports" in q:
            return [{
                "total": len(self.job_reports),
                "pending": sum(r["status"] == "pending" for r in self.job_reports),
                "investigating": sum(r["status"] == "investigating" for r in self.job_reports),
                "resolved": sum(r["status"] == "resolved" for r in self.job_reports),
                "dismissed": sum(r["status"] == "dismissed" for r in self.job_reports),
            }]
        return []

    @staticmethod
    def _not_expired(job: Dict[str, Any], today: str) -> bool:
        return not job.get("deadline") or job["deadline"] >= today

    def _filter_jobs(self, q: str, params: Tuple[Any, ...]) -> List[Dict[str, Any]]:
        idx = 0
        today = None
        if "j.deadline >= %s" in q:
            today = params[idx]
            idx += 1
        keyword = ""
        if "j.title LIKE %s" in q:
            keyword = str(params[idx]).strip("%").lower()
            idx += 3
        loc = ""
        if "LOWER(j.location) = LOWER(%s)" in q:
            loc = str(params[idx]).lower()
            idx += 1
        jtype = ""
        if "j.type = %s" in q:
            jtype = str(params[idx])
            idx += 1
        max_exp = None
        if "j.min_experience <= %s" in q:
            max_exp = int(params[idx])

        results = []
        for j in reversed(self.jobs):
            if j["status"] != "open" or (today and not self._not_expired(j, today)):
                continue
            c = next((x for x in self.companies if x["id"] == j["company_id"]), {})
            if keyword:
                skill_names = [
                    next((s["name"].lower() for s in self.skills if s["id"] == js["skill_id"]), "")
                    for js in self.job_skills if js["job_id"] == j["id"]
                ]
                hay = f"{j['title']} {c.get('name', '')} {' '.join(skill_names)}".lower()
                if keyword not in hay:
                    continue
            if loc and j["location"].lower() != loc:
                continue
            if jtype and j["type"] != jtype:
                continue
            if max_exp is not None and int(j["min_experience"]) > max_exp:
                continue
            results.append({**j, "company_name": c.get("name", ""), "company_location": c.get("location", "")})
        return results

    def execute(self, query: str, params: Tuple[Any, ...] = ()) -> int:
        q = " ".join(query.split())
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

        if q.startswith("INSERT INTO job_reports"):
            rid = self._next_id("job_reports")
            self.job_reports.append({
                "id": rid,
                "job_id": params[0],
                "employer_id": params[1],
                "reporter_id": params[2],
                "reason": params[3],
                "description": params[4],
                "evidence_url": params[5],
                "status": "pending",
                "admin_notes": "",
                "reviewed_by": None,
                "created_at": now,
                "updated_at": now,
            })
            return rid
        if q.startswith("UPDATE job_reports SET status"):
            rid = params[3]
            for report in self.job_reports:
                if report["id"] == rid:
                    report["status"] = params[0]
                    report["admin_notes"] = params[1]
                    report["reviewed_by"] = params[2]
                    report["updated_at"] = now
                    return 1
            return 0
        if q.startswith("INSERT INTO admin_alerts"):
            aid = self._next_id("admin_alerts")
            existing = next((a for a in self.admin_alerts if params[5] and a.get("dedupe_key") == params[5]), None)
            if existing:
                return existing["id"]
            self.admin_alerts.append({
                "id": aid,
                "title": params[0],
                "message": params[1],
                "category": params[2],
                "priority": params[3],
                "link": params[4],
                "dedupe_key": params[5],
                "is_read": 0,
                "created_at": now,
            })
            return aid
        if q.startswith("INSERT INTO audit_logs"):
            aid = self._next_id("audit_logs")
            self.audit_logs.append({
                "id": aid,
                "actor_id": params[0],
                "action": params[1],
                "target": params[2],
                "details": params[3],
                "created_at": now,
            })
            return aid
        if q.startswith("INSERT INTO users"):
            uid = self._next_id("users")
            verified = params[4] if len(params) > 4 else 1
            active = params[5] if len(params) > 5 else 1
            role = params[3] if len(params) > 3 else ("employer" if "'employer'" in q else "seeker")
            self.users.append({
                "id": uid,
                "name": params[0],
                "email": params[1],
                "password_hash": params[2],
                "role": role,
                "verified": verified,
                "active": active,
                "created_at": now,
            })
            return uid
        if q.startswith("UPDATE users SET verified = 1"):
            for u in self.users:
                if u["id"] == params[0]:
                    u["verified"] = 1
                    return 1
            return 0
        if q.startswith("UPDATE users SET password_hash"):
            for u in self.users:
                if u["id"] == params[1]:
                    u["password_hash"] = params[0]
                    return 1
            return 0
        if q.startswith("UPDATE users SET active"):
            for u in self.users:
                if u["id"] == params[1]:
                    u["active"] = params[0]
                    return 1
            return 0
        if q.startswith("UPDATE tokens SET used_at = NOW()"):
            for t in self.tokens:
                if t["user_id"] == params[0] and t["purpose"] == params[1] and t["used_at"] is None:
                    t["used_at"] = now
            return 1
        if q.startswith("INSERT INTO tokens"):
            tid = self._next_id("tokens")
            self.tokens.append({
                "id": tid,
                "user_id": params[0],
                "purpose": params[1],
                "token_hash": params[2],
                "expires_at": params[3],
                "used_at": None,
            })
            return tid
        if q.startswith("UPDATE tokens SET used_at = %s"):
            for t in self.tokens:
                if t["id"] == params[1]:
                    t["used_at"] = params[0]
                    return 1
            return 0
        if q.startswith("INSERT INTO candidate_profiles"):
            uid = params[0]
            existing = self.candidate_profiles.get(uid, {})
            self.candidate_profiles[uid] = {
                **existing,
                "user_id": uid,
                "headline": params[1],
                "education": params[2],
                "experience_years": params[3],
                "location": params[4],
                "preferences_json": params[5],
                "updated_at": now,
            }
            return 1
        if q.startswith("UPDATE candidate_profiles SET cv_filename"):
            uid = params[2]
            if uid in self.candidate_profiles:
                self.candidate_profiles[uid]["cv_filename"] = params[0]
                self.candidate_profiles[uid]["cv_path"] = params[1]
                return 1
            return 0
        if q.startswith("INSERT INTO skills"):
            sid = self._next_id("skills")
            category = params[1] if len(params) > 1 else "Technical"
            taxonomy_code = params[2] if len(params) > 2 else ""
            self.skills.append({"id": sid, "name": params[0], "category": category, "taxonomy_code": taxonomy_code})
            return sid
        if q.startswith("INSERT INTO candidate_skills"):
            self.candidate_skills.append({"user_id": params[0], "skill_id": params[1], "level": params[2]})
            return 1
        if q.startswith("DELETE FROM candidate_skills"):
            before = len(self.candidate_skills)
            self.candidate_skills = [
                cs for cs in self.candidate_skills
                if not (cs["user_id"] == params[0] and cs["skill_id"] == params[1])
            ]
            return before - len(self.candidate_skills)
        if q.startswith("INSERT INTO companies"):
            cid = self._next_id("companies")
            self.companies.append({
                "id": cid,
                "owner_id": params[0],
                "name": params[1],
                "description": params[2],
                "location": params[3],
                "website": params[4],
                "industry": params[5] if len(params) > 5 else "",
                "company_size": params[6] if len(params) > 6 else "",
                "created_at": now,
            })
            return cid
        if q.startswith("UPDATE companies SET verified = 0"):
            for c in self.companies:
                if c["id"] == params[0]:
                    c["verified"] = 0
                    return 1
            return 0
        if q.startswith("UPDATE companies"):
            for c in self.companies:
                owner_param = 6 if len(params) > 6 else 4
                if c["owner_id"] == params[owner_param]:
                    c.update({"name": params[0], "description": params[1], "location": params[2], "website": params[3]})
                    if len(params) > 6:
                        c.update({"industry": params[4], "company_size": params[5]})
                    return 1
            return 0
        if q.startswith("DELETE FROM job_skills"):
            self.job_skills = [js for js in self.job_skills if js["job_id"] != params[0]]
            return 1
        if q.startswith("INSERT INTO job_skills"):
            req = 1 if "VALUES (%s, %s, 1)" in q else 0
            self.job_skills.append({"job_id": params[0], "skill_id": params[1], "required": req})
            return 1
        if q.startswith("INSERT INTO jobs"):
            jid = self._next_id("jobs")
            if len(params) >= 10:
                job_type = params[4]
                salary = params[5]
                salary_min_npr = params[6]
                min_experience = params[7]
                education = params[8]
                remote_ok = params[9]
            elif len(params) == 6:
                job_type = params[4]
                salary = "NPR 50,000"
                salary_min_npr = 50000
                min_experience = params[5]
                education = "Bachelors"
                remote_ok = 0
            else:
                job_type = "Full-time"
                salary = "NPR 45,000"
                salary_min_npr = 45000
                min_experience = 1
                education = "Bachelors"
                remote_ok = 0
            self.jobs.append({
                "id": jid,
                "company_id": params[0],
                "title": params[1],
                "description": params[2],
                "location": params[3],
                "type": job_type,
                "salary": salary,
                "salary_min_npr": salary_min_npr,
                "min_experience": min_experience,
                "education": education,
                "remote_ok": remote_ok,
                "status": "open",
                "created_at": now,
            })
            return jid
        if q.startswith("UPDATE jobs SET title"):
            for j in self.jobs:
                if j["id"] == params[9] and j["company_id"] == params[10]:
                    j.update({
                        "title": params[0],
                        "description": params[1],
                        "location": params[2],
                        "type": params[3],
                        "salary": params[4],
                        "salary_min_npr": params[5],
                        "min_experience": params[6],
                        "education": params[7],
                        "remote_ok": params[8],
                    })
                    return 1
            return 0
        if q.startswith("UPDATE jobs SET status = %s WHERE id = %s AND company_id = %s"):
            for j in self.jobs:
                if j["id"] == params[1] and j["company_id"] == params[2]:
                    j["status"] = params[0]
                    return 1
            return 0
        if q.startswith("UPDATE jobs SET status = %s WHERE id = %s"):
            for j in self.jobs:
                if j["id"] == params[1]:
                    j["status"] = params[0]
                    return 1
            return 0
        if q.startswith("DELETE FROM jobs"):
            before = len(self.jobs)
            self.jobs = [j for j in self.jobs if not (j["id"] == params[0] and j["company_id"] == params[1])]
            return before - len(self.jobs)
        if q.startswith("INSERT INTO applications"):
            aid = self._next_id("applications")
            self.applications.append({
                "id": aid,
                "job_id": params[0],
                "user_id": params[1],
                "status": "Applied",
                "cover_note": params[2],
                "created_at": now,
                "updated_at": now,
            })
            return aid
        if q.startswith("INSERT INTO application_status_history"):
            history_id = self._next_id("application_status_history")
            self.application_status_history.append({
                "id": history_id,
                "application_id": params[0],
                "status": params[1],
                "changed_at": now,
            })
            return history_id
        if q.startswith("UPDATE applications SET status"):
            for a in self.applications:
                if a["id"] == params[1]:
                    a["status"] = params[0]
                    a["updated_at"] = now
                    return 1
            return 0
        if q.startswith("INSERT INTO notifications"):
            notif_id = self._next_id("notifications")
            self.notifications.append(
                {
                    "id": notif_id,
                    "user_id": params[0],
                    "message": params[1],
                    "link": params[2],
                    "is_read": 0,
                    "created_at": now,
                }
            )
            return notif_id
        if q.startswith("UPDATE notifications SET is_read = 1 WHERE id = %s"):
            for notification in self.notifications:
                if notification["id"] == params[0] and notification["user_id"] == params[1]:
                    notification["is_read"] = 1
                    return 1
            return 0
        if q.startswith("UPDATE notifications SET is_read = 1 WHERE user_id = %s"):
            updated = 0
            for notification in self.notifications:
                if notification["user_id"] == params[0] and not notification["is_read"]:
                    notification["is_read"] = 1
                    updated += 1
            return updated
        if q.startswith("INSERT IGNORE INTO saved_jobs"):
            user_id, job_id = params
            if any(
                item["user_id"] == user_id and item["job_id"] == job_id
                for item in self.saved_jobs
            ):
                return 0
            saved_id = self._next_id("saved_jobs")
            self.saved_jobs.append(
                {
                    "id": saved_id,
                    "user_id": user_id,
                    "job_id": job_id,
                    "created_at": now,
                }
            )
            return saved_id
        if q.startswith("DELETE FROM saved_jobs WHERE user_id = %s AND job_id = %s"):
            before = len(self.saved_jobs)
            self.saved_jobs = [
                item
                for item in self.saved_jobs
                if not (item["user_id"] == params[0] and item["job_id"] == params[1])
            ]
            return before - len(self.saved_jobs)
        if q.startswith("INSERT INTO skill_taxonomy"):
            relation = {
                "source_skill": params[0],
                "target_skill": params[1],
                "relation_type": params[2],
                "similarity_weight": float(params[3]),
                "source_standard": params[4],
            }
            existing = next(
                (
                    item
                    for item in self.skill_taxonomy
                    if item["source_skill"] == relation["source_skill"]
                    and item["target_skill"] == relation["target_skill"]
                    and item["source_standard"] == relation["source_standard"]
                ),
                None,
            )
            if existing:
                existing.update(relation)
            else:
                self.skill_taxonomy.append(relation)
            return 1
        return 0
