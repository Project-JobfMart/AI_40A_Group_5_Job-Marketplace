"""Candidate Profile Controller """
import re

from flask import flash, redirect, render_template, request, session, url_for

from app.controllers.base_controller import BaseController
from app.models.candidate_profile import CandidateProfile
from app.models.user import User

PHONE_PATTERN = re.compile(r"^[0-9+()\- ]{6,30}$")
FIELDS = ("name", "headline", "phone", "location", "education", "experience_years", "bio")


class CandidateProfileController(BaseController):
    def __init__(self):
        self.user_model = User()
        self.profile_model = CandidateProfile()

    def profile(self):
        user_id = session["user_id"]
        user = self.user_model.find_by_id(user_id)

        if request.method == "POST":
            form = {key: value.strip() for key, value in zip(FIELDS, self.get_form_data(*FIELDS))}

            error = self._check_profile(form)
            if error:
                flash(error, "danger")
                return render_template("profile.html", form=form, email=user["email"])

            self.user_model.update_name(user_id, form["name"])
            session["user_name"] = form["name"]

            data = {key: form[key] or None for key in FIELDS if key != "name"}
            data["experience_years"] = int(form["experience_years"] or 0)
            self.profile_model.save_for_user(user_id, data)

            flash("Profile saved successfully!", "success")
            return redirect(url_for("candidate_profile.profile"))

        saved = self.profile_model.find_by_user(user_id) or {}
        form = {key: "" if saved.get(key) is None else saved[key] for key in FIELDS}
        form["name"] = user["name"]
        return render_template("profile.html", form=form, email=user["email"])

    def _check_profile(self, form):
        """Return an error message, or None if the form is fine."""
        if not form["name"]:
            return "Name is required."
        limits = {"name": 100, "headline": 150, "location": 100, "education": 150, "bio": 2000}
        for field, limit in limits.items():
            if len(form[field]) > limit:
                return f"{field.title()} must be {limit} characters or fewer."
        if form["phone"] and not PHONE_PATTERN.match(form["phone"]):
            return "Phone can only contain digits, spaces, + ( ) and -."
        years = form["experience_years"] or "0"
        if not years.isdecimal() or int(years) > 60:
            return "Experience must be a whole number from 0 to 60."
        return None