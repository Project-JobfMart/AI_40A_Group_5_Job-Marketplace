import os
import re
import uuid
from datetime import datetime

from flask import current_app

from app.database import db
from app.models.candidate_profile import CandidateProfile

# Same lists as the Post a Job form, so profiles and jobs can be matched exactly.
PROVINCES = ["Koshi Province", "Madhesh Province", "Bagmati Province", "Gandaki Province",
             "Lumbini Province", "Karnali Province", "Sudurpashchim Province"]
JOB_TYPES = ["Full-time", "Part-time", "Contract", "Internship", "Freelance"]
AVAILABILITY = ["Immediately", "2 Weeks Notice", "1 Month Notice", "3 Months Notice"]
LEVELS = ["Beginner", "Intermediate", "Advanced", "Expert"]
MAX_CV = 5 * 1024 * 1024


def _s(v):
    return v.strip() if isinstance(v, str) else ""


def _int(v):
    try:
        return int(str(v).strip())
    except (TypeError, ValueError):
        return None


def _list(d, key):
    return [x for x in (d.get(key) or []) if isinstance(x, dict)]


def clean_and_validate(d):
    """Return (clean_data, errors). Error keys match the form's data-path values."""
    e, out = {}, {}
    out["headline"] = _s(d.get("headline"))
    if not 3 <= len(out["headline"]) <= 100:
        e["headline"] = "Headline must be 3–100 characters."
    out["phone"] = _s(d.get("phone"))
    if out["phone"] and not re.fullmatch(r"\+?[0-9\s\-]{7,16}", out["phone"]):
        e["phone"] = "Enter a valid phone number."
    out["province"] = _s(d.get("province"))
    if out["province"] not in PROVINCES:
        e["province"] = "Select a province."
    out["city"] = _s(d.get("city"))
    if not out["city"]:
        e["city"] = "City is required."
    out["location"] = _s(d.get("location"))

    for kind, req in (("experience", ("title", "company")), ("education", ("degree", "institution"))):
        out[kind] = []
        for i, x in enumerate(_list(d, kind)):
            it = {k: _s(x.get(k)) for k in (*req, "start", "end", "description")}
            for k in (*req, "start"):
                if not it[k]:
                    e[f"{kind}.{i}.{k}"] = "Required."
            if it["start"] and it["end"] and it["end"] < it["start"]:
                e[f"{kind}.{i}.end"] = "End must be after start."
            out[kind].append(it)

    seen, out["skills"] = set(), []
    for i, x in enumerate(_list(d, "skills")):
        name, lv = _s(x.get("name")), _s(x.get("level"))
        if not name:
            e[f"skills.{i}.name"] = "Required."
        elif name.lower() in seen:
            e[f"skills.{i}.name"] = "Duplicate skill."
        seen.add(name.lower())
        if lv not in LEVELS:
            e[f"skills.{i}.level"] = "Pick a level."
        out["skills"].append({"name": name, "level": lv})

    pr = d.get("prefs") if isinstance(d.get("prefs"), dict) else {}
    nums = {}
    for k in ("salary_min", "salary_max"):
        raw = _s(str(pr.get(k) or ""))
        nums[k] = _int(raw) if raw else None
        if raw and (nums[k] is None or nums[k] < 0):
            e[f"prefs.{k}"] = "Enter a positive number."
    if None not in nums.values() and nums["salary_min"] > nums["salary_max"]:
        e["prefs.salary_max"] = "Maximum must be at least the minimum."
    jt, av = _s(pr.get("job_type")), _s(pr.get("availability"))
    if jt and jt not in JOB_TYPES:
        e["prefs.job_type"] = "Choose a valid job type."
    if av and av not in AVAILABILITY:
        e["prefs.availability"] = "Choose a valid option."
    out["prefs"] = {"locations": _s(pr.get("locations")), **nums, "job_type": jt, "availability": av}
    return out, e


def completeness(d, has_cv):
    p = d.get("prefs") or {}
    checks = [d.get("headline"), d.get("phone"), d.get("province") and d.get("city"),
              d.get("experience"), d.get("education"), d.get("skills"),
              p.get("locations"), p.get("salary_min") or p.get("salary_max"),
              p.get("job_type"), p.get("availability"), has_cv]
    return round(sum(1 for c in checks if c) / len(checks) * 100)


class CandidateProfileController:
    @staticmethod
    def get_or_create(user):
        p = CandidateProfile.query.filter_by(user_id=user.id).first()
        if not p:
            p = CandidateProfile(user_id=user.id, data={})
            db.session.add(p)
            db.session.commit()
        return p

    @staticmethod
    def to_dict(p, user):
        base = {"headline": "", "phone": "", "province": "", "city": "", "location": "",
                "experience": [], "education": [], "skills": [],
                "prefs": {"locations": "", "salary_min": None, "salary_max": None, "job_type": "", "availability": ""}}
        cv = None
        if p.cv_stored:
            cv = {"name": p.cv_name, "size": p.cv_size, "uploaded": p.cv_uploaded_at.strftime("%b %d, %Y")}
        name = getattr(user, "full_name", None) or getattr(user, "name", None) or getattr(user, "username", "")
        return {**base, **(p.data or {}), "cv": cv, "completeness": p.completeness or 0,
                "name": name, "email": getattr(user, "email", "")}

    @staticmethod
    def save(user, payload):
        clean, errors = clean_and_validate(payload or {})
        if errors:
            return None, errors
        p = CandidateProfileController.get_or_create(user)
        p.data = clean
        p.completeness = completeness(clean, bool(p.cv_stored))
        db.session.commit()
        return CandidateProfileController.to_dict(p, user), {}

    @staticmethod
    def cv_dir():
        path = os.path.join(current_app.instance_path, "cv_uploads")
        os.makedirs(path, exist_ok=True)
        return path

    @staticmethod
    def save_cv(user, file):
        if not file or not file.filename:
            return None, "Choose a file."
        ext = os.path.splitext(file.filename)[1].lower()
        blob = file.read(MAX_CV + 1)
        if ext not in (".pdf", ".docx") or len(blob) > MAX_CV:
            return None, "Upload a PDF or DOCX up to 5 MB."
        if not (blob.startswith(b"%PDF") if ext == ".pdf" else blob.startswith(b"PK\x03\x04")):
            return None, "That file doesn't look like a valid " + ext[1:].upper() + "."
        p = CandidateProfileController.get_or_create(user)
        if p.cv_stored:
            try:
                os.remove(os.path.join(CandidateProfileController.cv_dir(), p.cv_stored))
            except OSError:
                pass
        p.cv_stored = f"{user.id}_{uuid.uuid4().hex}{ext}"
        with open(os.path.join(CandidateProfileController.cv_dir(), p.cv_stored), "wb") as f:
            f.write(blob)
        p.cv_name, p.cv_size, p.cv_uploaded_at = os.path.basename(file.filename), len(blob), datetime.utcnow()
        p.completeness = completeness(p.data or {}, True)
        db.session.commit()
        return CandidateProfileController.to_dict(p, user), None