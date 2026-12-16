"""Pytest fixtures and in-memory Database test double for Jobmart Nepal (Stories 1-30)."""

from datetime import datetime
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
            "taxonomy_relations": 0,
            "jobs": 0,
            "applications": 0,
            "notifications": 0,
            "audit_logs": 0,
            "evaluation_pairs": 0,
        }
        self.users: List[Dict[str, Any]] = []
        self.tokens: List[Dict[str, Any]] = []
        self.candidate_profiles: Dict[int, Dict[str, Any]] = {}
        self.companies: List[Dict[str, Any]] = []
        self.skills: List[Dict[str, Any]] = []
        self.taxonomy_relations: List[Dict[str, Any]] = []
        self.candidate_skills: List[Dict[str, Any]] = []
        self.jobs: List[Dict[str, Any]] = []
        self.job_skills: List[Dict[str, Any]] = []
        self.applications: List[Dict[str, Any]] = []
        self.saved_jobs: List[Tuple[int, int]] = []
        self.match_scores: Dict[Tuple[int, int], Dict[str, Any]] = {}
        self.notifications: List[Dict[str, Any]] = []
        self.audit_logs: List[Dict[str, Any]] = []
        self.evaluation_pairs: List[Dict[str, Any]] = []

    def _next_id(self, table: str) -> int:
        self._seq[table] += 1
        return self._seq[table]

    def fetch_one(self, query: str, params: Tuple[Any, ...] = ()) -> Optional[Dict[str, Any]]:
        rows = self.fetch_all(query, params)
        return dict(rows[0]) if rows else None

    def fetch_all(self, query: str, params: Tuple[Any, ...] = ()) -> List[Dict[str, Any]]:
        q = " ".join(query.split())

        if "SELECT id, name, email, role, verified, active FROM users WHERE id = %s" in q:
            return [u for u in self.users if u["id"] == params[0]]
        if "SELECT id, name, email, password_hash, role, verified, active, created_at FROM users WHERE email = %s" in q:
            return [u for u in self.users if u["email"] == params[0]]
        if "SELECT id, name, email, password_hash, role, verified, active, created_at FROM users WHERE id = %s" in q:
            return [u for u in self.users if u["id"] == params[0]]
        if "SELECT COUNT(*) AS cnt FROM notifications WHERE user_id = %s AND is_read = 0" in q:
            cnt = sum(1 for n in self.notifications if n["user_id"] == params[0] and not n["is_read"])
            return [{"cnt": cnt}]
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
                "employer_user_id": c.get("owner_id"),
            }]
        if "FROM jobs j WHERE j.company_id = %s" in q:
            cid = params[0]
            rows = []
            for j in reversed(self.jobs):
                if j["company_id"] == cid:
                    cnt = sum(1 for a in self.applications if a["job_id"] == j["id"])
                    rows.append({**j, "applicant_count": cnt})
            return rows
        if "FROM jobs j JOIN companies c ON c.id = j.company_id WHERE j.status = 'open'" in q:
            rows = []
            for j in reversed(self.jobs):
                if j["status"] == "open":
                    c = next((x for x in self.companies if x["id"] == j["company_id"]), {})
                    rows.append({**j, "company_name": c.get("name", ""), "company_location": c.get("location", "")})
            return rows[: params[0]]
        if "SELECT COUNT(*) AS total FROM jobs j JOIN companies c ON c.id = j.company_id WHERE" in q:
            filtered = self._filter_jobs(q, params)
            return [{"total": len(filtered)}]
        if "SELECT j.*, c.name AS company_name, c.location AS company_location FROM jobs j JOIN companies c ON c.id = j.company_id WHERE" in q:
            limit, offset = params[-2], params[-1]
            filtered = self._filter_jobs(q, params[:-2])
            return filtered[offset : offset + limit]
        if "SELECT job_id FROM saved_jobs WHERE user_id = %s" in q:
            return [{"job_id": jid} for uid, jid in self.saved_jobs if uid == params[0]]
        if "FROM saved_jobs sj JOIN jobs j ON j.id = sj.job_id" in q:
            uid = params[0]
            out = []
            for suid, jid in self.saved_jobs:
                if suid == uid:
                    j = next((x for x in self.jobs if x["id"] == jid), None)
                    if j:
                        c = next((x for x in self.companies if x["id"] == j["company_id"]), {})
                        out.append({**j, "company_name": c.get("name", ""), "saved_at": "now"})
            return out
        if "FROM applications WHERE job_id = %s AND user_id = %s" in q:
            return [a for a in self.applications if a["job_id"] == params[0] and a["user_id"] == params[1]]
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
                    ms = self.match_scores.get((jid, a["user_id"]), {})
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
                        "match_total": ms.get("total"),
                        "match_skills": ms.get("skills"),
                        "match_experience": ms.get("experience"),
                        "match_education": ms.get("education"),
                        "match_location": ms.get("location"),
                        "match_preferences": ms.get("preferences"),
                        "explanation_json": ms.get("explanation_json"),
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
        if "COUNT(a.id) AS total_applicants" in q:
            cid = params[0]
            job_ids = {j["id"] for j in self.jobs if j["company_id"] == cid}
            apps = [a for a in self.applications if a["job_id"] in job_ids]
            return [{
                "total_applicants": len(apps),
                "shortlisted_count": sum(1 for a in apps if a["status"] == "Shortlisted"),
                "interview_count": sum(1 for a in apps if a["status"] == "Interview"),
            }]
        if "FROM notifications WHERE user_id = %s ORDER BY" in q:
            return [n for n in reversed(self.notifications) if n["user_id"] == params[0]]
        if "FROM taxonomy_relations tr" in q:
            out = []
            for tr in reversed(self.taxonomy_relations):
                s1 = next((s for s in self.skills if s["id"] == tr["source_skill_id"]), {})
                s2 = next((s for s in self.skills if s["id"] == tr["target_skill_id"]), {})
                out.append({
                    **tr,
                    "source_skill": s1.get("name", ""),
                    "target_skill": s2.get("name", ""),
                })
            return out
        if "FROM evaluation_pairs ep" in q:
            return list(self.evaluation_pairs)
        if "SELECT id FROM users WHERE role = 'seeker'" in q:
            return [{"id": u["id"]} for u in self.users if u["role"] == "seeker"]
        if "SELECT id FROM jobs" in q:
            return [{"id": j["id"]} for j in self.jobs]
        if "FROM users WHERE" in q and "ORDER BY created_at DESC" in q:
            return [u for u in reversed(self.users)]
        if "FROM jobs j JOIN companies c ON c.id = j.company_id JOIN users u ON u.id = c.owner_id WHERE" in q:
            out = []
            for j in reversed(self.jobs):
                c = next((x for x in self.companies if x["id"] == j["company_id"]), {})
                u = next((x for x in self.users if x["id"] == c.get("owner_id")), {})
                out.append({**j, "company_name": c.get("name", ""), "owner_email": u.get("email", "")})
            return out
        if "FROM audit_logs al" in q:
            out = []
            for log in reversed(self.audit_logs):
                u = next((x for x in self.users if x["id"] == log.get("actor_id")), {})
                out.append({**log, "actor_name": u.get("name"), "actor_email": u.get("email")})
            return out[: params[0]]
        if "SELECT (SELECT COUNT(*) FROM users) AS users_count" in q:
            return [{
                "users_count": len(self.users),
                "open_jobs_count": sum(1 for j in self.jobs if j["status"] == "open"),
                "applications_count": len(self.applications),
                "eval_pairs_count": len(self.evaluation_pairs),
                "taxonomy_count": len(self.taxonomy_relations),
            }]
        return []

    def _filter_jobs(self, q: str, params: Tuple[Any, ...]) -> List[Dict[str, Any]]:
        idx = 0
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
            if j["status"] != "open":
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
        now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

        if q.startswith("INSERT INTO users"):
            uid = self._next_id("users")
            self.users.append({
                "id": uid,
                "name": params[0],
                "email": params[1],
                "password_hash": params[2],
                "role": params[3],
                "verified": params[4],
                "active": 1,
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
            self.skills.append({"id": sid, "name": params[0], "category": params[1], "taxonomy_code": params[2]})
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
                "created_at": now,
            })
            return cid
        if q.startswith("UPDATE companies"):
            for c in self.companies:
                if c["owner_id"] == params[4]:
                    c.update({"name": params[0], "description": params[1], "location": params[2], "website": params[3]})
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
            self.jobs.append({
                "id": jid,
                "company_id": params[0],
                "title": params[1],
                "description": params[2],
                "location": params[3],
                "type": params[4],
                "salary": params[5],
                "salary_min_npr": params[6],
                "min_experience": params[7],
                "education": params[8],
                "remote_ok": params[9],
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
        if q.startswith("INSERT IGNORE INTO saved_jobs"):
            pair = (params[0], params[1])
            if pair not in self.saved_jobs:
                self.saved_jobs.append(pair)
            return 1
        if q.startswith("DELETE FROM saved_jobs"):
            pair = (params[0], params[1])
            self.saved_jobs = [p for p in self.saved_jobs if p != pair]
            return 1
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
        if q.startswith("UPDATE applications SET status"):
            for a in self.applications:
                if a["id"] == params[1]:
                    a["status"] = params[0]
                    a["updated_at"] = now
                    return 1
            return 0
        if q.startswith("INSERT INTO notifications"):
            nid = self._next_id("notifications")
            self.notifications.append({
                "id": nid,
                "user_id": params[0],
                "message": params[1],
                "link": params[2],
                "is_read": 0,
                "created_at": now,
            })
            return nid
        if q.startswith("UPDATE notifications SET is_read = 1 WHERE id"):
            for n in self.notifications:
                if n["id"] == params[0] and n["user_id"] == params[1]:
                    n["is_read"] = 1
                    return 1
            return 0
        if q.startswith("UPDATE notifications SET is_read = 1 WHERE user_id"):
            for n in self.notifications:
                if n["user_id"] == params[0]:
                    n["is_read"] = 1
            return 1
        if q.startswith("INSERT INTO match_scores"):
            self.match_scores[(params[0], params[1])] = {
                "job_id": params[0],
                "user_id": params[1],
                "total": params[2],
                "skills": params[3],
                "experience": params[4],
                "education": params[5],
                "location": params[6],
                "preferences": params[7],
                "explanation_json": params[8],
            }
            return 1
        if q.startswith("INSERT INTO taxonomy_relations"):
            tid = self._next_id("taxonomy_relations")
            self.taxonomy_relations.append({
                "id": tid,
                "source_skill_id": params[0],
                "target_skill_id": params[1],
                "relation_type": params[2],
                "similarity_weight": params[3],
                "source_standard": params[4],
            })
            return tid
        if q.startswith("INSERT INTO evaluation_pairs"):
            eid = self._next_id("evaluation_pairs")
            self.evaluation_pairs = [
                p for p in self.evaluation_pairs
                if not (p["job_id"] == params[0] and p["candidate_user_id"] == params[1])
            ]
            self.evaluation_pairs.append({
                "id": eid,
                "job_id": params[0],
                "candidate_user_id": params[1],
                "relevance_label": params[2],
                "notes": params[3],
                "labeled_by": params[4],
                "created_at": now,
            })
            return eid
        if q.startswith("INSERT INTO audit_logs"):
            lid = self._next_id("audit_logs")
            self.audit_logs.append({
                "id": lid,
                "actor_id": params[0],
                "action": params[1],
                "target": params[2],
                "details": params[3],
                "created_at": now,
            })
            return lid
        return 0
