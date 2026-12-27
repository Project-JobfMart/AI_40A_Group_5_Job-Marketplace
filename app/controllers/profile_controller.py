"""Candidate profile, skills, company profile, and private CV upload controller (Stories 7, 8, 9, 13)."""

import os
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from flask import current_app
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

from app.controllers.alert_controller import AlertService
from app.models.application_model import ApplicationModel
from app.models.profile_model import ProfileModel

COMPANY_SIZE_OPTIONS = ("1-10", "11-50", "51-200", "201-500", "501-1,000", "1,001+")


class ProfileController:
    """Handles seeker profiles, skills, employer company setup, and secure CV files."""

    def __init__(self, db) -> None:
        self.db = db
        self.profiles = ProfileModel(db)
        self.applications = ApplicationModel(db)

    def get_seeker_workspace(self, user_id: int) -> Dict[str, Any]:
        profile = self.profiles.get_candidate_profile(user_id)
        skills = self.profiles.get_candidate_skills(user_id)
        return {"profile": profile, "skills": skills}

    @staticmethod
    def profile_completeness(profile: Optional[Dict[str, Any]], skills: List[Dict[str, Any]]) -> int:
        profile_saved = bool(profile and profile.get("updated_at"))
        preferences = (profile or {}).get("preferences") or {}
        completed = (
            bool(profile and profile.get("headline")),
            profile_saved and bool(profile and profile.get("education")),
            profile_saved and profile is not None and profile.get("experience_years") is not None,
            profile_saved and bool(profile and profile.get("location")),
            bool(
                preferences.get("job_types")
                or preferences.get("remote_preferred")
                or preferences.get("min_salary_npr", 0)
            ),
            bool(skills),
            bool(profile and profile.get("cv_path")),
            bool(profile and profile.get("photo_path")),
        )
        return int(round(sum(completed) * 100 / len(completed)))

    def save_seeker_profile(
        self,
        user_id: int,
        headline: str,
        education: str,
        experience_years: Any,
        location: str,
        job_types: List[str],
        min_salary_npr: Any,
        remote_preferred: bool,
    ) -> Tuple[bool, str]:
        if not (location or "").strip():
            return False, "Preferred location is required."
        try:
            exp = max(0, int(experience_years or 0))
        except (TypeError, ValueError):
            return False, "Experience years must be a whole number."
        try:
            salary = max(0, int(min_salary_npr or 0))
        except (TypeError, ValueError):
            return False, "Minimum expected salary must be a whole number."

        preferences = {
            "job_types": [t.strip() for t in job_types if t and t.strip()],
            "min_salary_npr": salary,
            "remote_preferred": bool(remote_preferred),
        }
        self.profiles.upsert_candidate_profile(
            user_id=user_id,
            headline=headline or "",
            education=education or "Bachelors",
            experience_years=exp,
            location=location,
            preferences=preferences,
        )
        return True, "Candidate profile saved."

    def add_skill(self, user_id: int, skill_name: str, level: str) -> Tuple[bool, str]:
        clean = " ".join((skill_name or "").strip().split())
        if len(clean) < 1 or len(clean) > 80:
            return False, "Skill name must be between 1 and 80 characters."
        sid = self.profiles.add_candidate_skill(user_id, clean, level)
        if sid == 0:
            return False, f"'{clean}' is already in your skill list."
        return True, f"Added '{clean}' ({level})."

    def remove_skill(self, user_id: int, skill_id: int) -> Tuple[bool, str]:
        removed = self.profiles.remove_candidate_skill(user_id, skill_id)
        if not removed:
            return False, "Skill was not found on your profile."
        return True, "Skill removed."

    def upload_cv(self, user_id: int, file_storage: Optional[FileStorage]) -> Tuple[bool, str]:
        if not file_storage or not file_storage.filename:
            return False, "Please choose a CV file (.pdf or .docx)."

        original_name = secure_filename(file_storage.filename)
        if "." not in original_name:
            return False, "File must have a valid extension (.pdf or .docx)."
        ext = original_name.rsplit(".", 1)[1].lower()
        allowed = current_app.config.get("ALLOWED_CV_EXTENSIONS", {"pdf", "docx"})
        if ext not in allowed:
            return False, f"Unsupported file type '.{ext}'. Allowed: PDF, DOCX."

        file_storage.stream.seek(0, os.SEEK_END)
        size_bytes = file_storage.stream.tell()
        file_storage.stream.seek(0)

        max_bytes = int(current_app.config.get("UPLOAD_MAX_MB", 5)) * 1024 * 1024
        if size_bytes == 0:
            return False, "Uploaded CV file is empty."
        if size_bytes > max_bytes:
            return False, f"File exceeds {current_app.config.get('UPLOAD_MAX_MB', 5)} MB limit."

        upload_dir = Path(current_app.config["UPLOAD_FOLDER"])
        upload_dir.mkdir(parents=True, exist_ok=True)
        stored_name = f"cv_u{user_id}_{uuid.uuid4().hex[:12]}.{ext}"
        dest = upload_dir / stored_name
        file_storage.save(str(dest))

        # Remove previous CV file if one existed
        existing = self.profiles.get_candidate_profile(user_id)
        old_stored = existing.get("cv_path") if existing else None
        if old_stored and old_stored != stored_name:
            old_path = upload_dir / Path(old_stored).name
            if old_path.exists():
                try:
                    old_path.unlink()
                except OSError:
                    pass

        self.profiles.update_cv_path(user_id, original_name, stored_name)
        return True, f"Uploaded private CV '{original_name}'."

    def resolve_cv_download(
        self,
        requester: Dict[str, Any],
        target_user_id: int,
    ) -> Tuple[Optional[Path], Optional[str], Optional[str]]:
        """Verify privacy rules (Story 13) before returning private CV file path."""
        req_id = int(requester["id"])
        role = requester.get("role")
        allowed = False
        if req_id == int(target_user_id) or role == "admin":
            allowed = True
        elif role == "employer":
            allowed = self.applications.has_employer_access_to_candidate(req_id, target_user_id)

        if not allowed:
            return None, None, "Forbidden: you do not have access to this private CV."

        profile = self.profiles.get_candidate_profile(target_user_id)
        if not profile or not profile.get("cv_path"):
            return None, None, "No CV has been uploaded for this candidate."

        safe_name = Path(profile["cv_path"]).name
        full_path = Path(current_app.config["UPLOAD_FOLDER"]) / safe_name
        if not full_path.exists():
            return None, None, "CV file could not be located on disk."
        return full_path, profile.get("cv_filename") or safe_name, None

    def save_company_profile(
        self,
        owner_id: int,
        name: str,
        description: str,
        location: str,
        website: str,
        industry: str = "",
        company_size: str = "",
    ) -> Tuple[bool, str]:
        if len((name or "").strip()) < 2:
            return False, "Company name must be at least 2 characters."
        if len((description or "").strip()) < 10:
            return False, "Company description must be at least 10 characters."
        if not (location or "").strip():
            return False, "Company location is required."
        if industry is not None and not isinstance(industry, str):
            return False, "Industry must be text."
        if company_size is not None and not isinstance(company_size, str):
            return False, "Company size must be text."
        clean_industry = (industry or "").strip()
        if clean_industry and not 2 <= len(clean_industry) <= 100:
            return False, "Industry must be between 2 and 100 characters."
        clean_company_size = (company_size or "").strip()
        if clean_company_size and clean_company_size not in COMPANY_SIZE_OPTIONS:
            return False, "Please select a valid company size."
        clean_web = (website or "").strip()
        if clean_web and not (clean_web.startswith("http://") or clean_web.startswith("https://")):
            clean_web = "https://" + clean_web

        existing_company = self.profiles.get_company_by_owner(owner_id)
        verification_requested = (
            not existing_company or existing_company["name"] != name.strip()
        )
        company_id = self.profiles.upsert_company(
            owner_id, name, description, location, clean_web,
            clean_industry, clean_company_size,
        )
        if verification_requested:
            AlertService(self.db).verification_requested(company_id)
        return True, "Company profile saved."
