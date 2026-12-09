"""
Candidate Controller - Profile (#7) and Skills Management (#8).
"""
from flask import flash, render_template, request, session

from app.controllers.base_controller import BaseController
from app.models.candidate_profile import CandidateProfile
from app.models.candidate_skill import CandidateSkill
from app.models.user import User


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
