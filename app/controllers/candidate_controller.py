"""
Candidate Controller - Profile (#7) and Skills Management (#8).
"""
import io
import os
import uuid
import zipfile

from flask import (
    abort,
    current_app,
    flash,
    render_template,
    request,
    send_from_directory,
    session,
)
from werkzeug.security import safe_join
from werkzeug.utils import secure_filename

from app.controllers.base_controller import BaseController
from app.models.candidate_profile import CandidateProfile
from app.models.candidate_skill import CandidateSkill
from app.models.user import User

MAX_CV_SIZE = 5 * 1024 * 1024
ALLOWED_CV_EXTENSIONS = {".pdf", ".docx"}


class CandidateController(BaseController):
    def __init__(self):
        self.skill_model = CandidateSkill()

    def profile(self):
        user_id = self.get_current_user_id()
        user = User.find_by_id(user_id) or {}
        profile = CandidateProfile.get_by_user(user_id) or {}

        if request.method == "POST":
            name, headline, phone, location, education, exp_raw, bio = self.get_form_data(
                "name", "headline", "phone", "location", "education", "experience_years", "bio"
            )
            errors = {}
            if not 2 <= len(name) <= 100:
                errors["name"] = "Enter your full name (2 to 100 characters)."
            if len(headline) > 150:
                errors["headline"] = "Headline must be under 150 characters."
            if len(phone) > 30:
                errors["phone"] = "Phone must be under 30 characters."
            if len(location) > 100:
                errors["location"] = "Location must be under 100 characters."
            if len(education) > 150:
                errors["education"] = "Education must be under 150 characters."
            exp_str = exp_raw or "0"
            if not exp_str.isdigit() or int(exp_str) > 50:
                errors["experience_years"] = "Experience must be a whole number from 0 to 50."

            form_profile = {
                "name": name,
                "headline": headline,
                "phone": phone,
                "location": location,
                "education": education,
                "experience_years": exp_str,
                "bio": bio,
            }
            if errors:
                for msg in errors.values():
                    flash(msg, "danger")
                return render_template(
                    "seeker/candidate_profile.html",
                    profile=form_profile,
                    user=user,
                    errors=errors,
                    skills=self.skill_model.find_by_user(user_id),
                )

            User.update_name(user_id, name)
            session["user_name"] = name
            CandidateProfile.save(
                user_id,
                {
                    "headline": headline,
                    "phone": phone,
                    "location": location,
                    "education": education,
                    "experience_years": int(exp_str),
                    "bio": bio,
                },
            )
            return self.flash_and_redirect("Profile updated successfully!", "success", "candidate.profile")

        merged = {
            "name": user.get("name", session.get("user_name", "")),
            "headline": profile.get("headline") or "",
            "phone": profile.get("phone") or "",
            "location": profile.get("location") or "",
            "education": profile.get("education") or "",
            "experience_years": profile.get("experience_years") if profile.get("experience_years") is not None else 0,
            "bio": profile.get("bio") or "",
        }
        return render_template(
            "seeker/candidate_profile.html",
            profile=merged,
            user=user,
            errors={},
            skills=self.skill_model.find_by_user(user_id),
        )

    def skills(self):
        user_id = self.get_current_user_id()
        skills = self.skill_model.find_by_user(user_id)
        return render_template(
            "skills.html",
            skills=skills,
            levels=CandidateSkill.LEVELS,
        )

    def add_skill(self):
        user_id = self.get_current_user_id()
        skill, level = self.get_form_data("skill", "level")
        if not skill or len(skill) > 60:
            return self.flash_and_redirect(
                "Enter a skill name (1 to 60 characters).", "danger", "candidate.skills"
            )
        if level not in CandidateSkill.LEVELS:
            return self.flash_and_redirect("Choose a valid skill level.", "danger", "candidate.skills")

        self.skill_model.add_or_update(user_id, skill, level)
        return self.flash_and_redirect(f"Skill '{skill}' saved.", "success", "candidate.skills")

    def delete_skill(self, skill_id):
        self.skill_model.delete_owned(skill_id, self.get_current_user_id())
        return self.flash_and_redirect("Skill removed.", "success", "candidate.skills")

    def cv(self):
        user_id = self.get_current_user_id()
        current_cv = CandidateProfile.get_cv_by_user(user_id)

        if request.method == "POST":
            if (
                request.content_length is not None
                and request.content_length > MAX_CV_SIZE + 64 * 1024
            ):
                return self.flash_and_redirect(
                    "CV files must be 5 MB or smaller.", "warning", "candidate.cv"
                )
            uploaded = request.files.get("cv")
            if not uploaded or not uploaded.filename:
                return self.flash_and_redirect(
                    "Choose a PDF or DOCX file to upload.", "warning", "candidate.cv"
                )

            original_name = secure_filename(uploaded.filename)[:255]
            extension = os.path.splitext(original_name)[1].lower()
            if not original_name or extension not in ALLOWED_CV_EXTENSIONS:
                return self.flash_and_redirect(
                    "Choose a PDF or DOCX file.", "warning", "candidate.cv"
                )

            data = uploaded.stream.read(MAX_CV_SIZE + 1)
            if len(data) > MAX_CV_SIZE:
                return self.flash_and_redirect(
                    "CV files must be 5 MB or smaller.", "warning", "candidate.cv"
                )
            if not self._valid_cv_content(extension, data):
                return self.flash_and_redirect(
                    "The file contents do not match a valid PDF or DOCX file.",
                    "warning",
                    "candidate.cv",
                )

            folder = self._cv_folder()
            os.makedirs(folder, exist_ok=True)
            stored_name = f"{uuid.uuid4().hex}{extension}"
            path = os.path.join(folder, stored_name)
            with open(path, "xb") as saved_file:
                saved_file.write(data)

            try:
                CandidateProfile.save_cv(
                    user_id, stored_name, original_name, len(data)
                )
            except Exception:
                try:
                    os.remove(path)
                except OSError:
                    current_app.logger.warning("Could not remove an incomplete CV upload.")
                raise

            old_name = (current_cv or {}).get("cv_filename")
            old_path = self._resolve_cv_path(old_name)
            if old_path and os.path.isfile(old_path):
                try:
                    os.remove(old_path)
                except OSError:
                    current_app.logger.warning("Could not remove a replaced CV file.")

            return self.flash_and_redirect(
                "CV uploaded successfully.", "success", "candidate.cv"
            )

        return render_template(
            "seeker/cv_upload.html",
            cv=current_cv,
            max_size_mb=MAX_CV_SIZE // (1024 * 1024),
        )

    def download_cv(self):
        cv = CandidateProfile.get_cv_by_user(self.get_current_user_id())
        path = self._resolve_cv_path((cv or {}).get("cv_filename"))
        if not path or not os.path.isfile(path):
            abort(404)
        folder = self._cv_folder()
        filename = os.path.basename(path)
        download_name = (
            secure_filename((cv or {}).get("cv_original_name") or "") or filename
        )
        response = send_from_directory(
            folder, filename, as_attachment=True, download_name=download_name
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "private, no-store"
        return response

    @staticmethod
    def _valid_cv_content(extension, data):
        if extension == ".pdf":
            return data.startswith(b"%PDF-")
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                return "word/document.xml" in archive.namelist()
        except zipfile.BadZipFile:
            return False

    @staticmethod
    def _cv_folder():
        return current_app.config.get("CV_UPLOAD_FOLDER") or os.path.join(
            current_app.instance_path, "cv_uploads"
        )

    def _resolve_cv_path(self, stored_name):
        if (
            not stored_name
            or stored_name != os.path.basename(stored_name)
            or "\\" in stored_name
            or "/" in stored_name
            or os.path.splitext(stored_name)[1].lower() not in ALLOWED_CV_EXTENSIONS
        ):
            return None
        return safe_join(self._cv_folder(), stored_name)
