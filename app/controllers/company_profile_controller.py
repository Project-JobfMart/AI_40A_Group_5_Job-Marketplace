"""
Company Controller - company profile for employers (User Story #9).
Only the "employer" role can reach this page (employer_required).
"""
from flask import flash, render_template, request

from app.controllers.base_controller import BaseController
from app.models.company_profile import CompanyProfile

COMPANY_SIZES = ("1-10", "11-50", "51-200", "201-500", "500+")


class CompanyController(BaseController):
    def __init__(self):
        self.company_model = CompanyProfile()

    def company(self):
        user_id = self.get_current_user_id()
        keys = ("company_name", "industry", "company_size", "website", "location", "description")

        if request.method == "POST":
            form = dict(zip(keys, self.get_form_data(*keys)))
            error = self._check(form)
            if error:
                flash(error, "danger")
                return render_template("company.html", form=form, sizes=COMPANY_SIZES)

            self.company_model.save_for_user(
                user_id, {key: form[key] or None for key in keys}
            )
            return self.flash_and_redirect(
                "Company profile saved successfully!", "success", "company.company"
            )

        saved = self.company_model.find_by_user(user_id) or {}
        form = {key: ("" if saved.get(key) is None else saved.get(key)) for key in keys}
        return render_template("company.html", form=form, sizes=COMPANY_SIZES)

    def _check(self, form):
        """Return an error message, or None if the form is fine."""
        if not form["company_name"]:
            return "Company name is required."
        if len(form["company_name"]) > 150:
            return "Company name must be under 150 characters."
        if len(form["industry"]) > 100:
            return "Industry must be under 100 characters."
        if form["company_size"] and form["company_size"] not in COMPANY_SIZES:
            return "Invalid company size."
        # Only http(s) links: stops javascript: links being saved
        if form["website"] and (len(form["website"]) > 200 or
                                not form["website"].lower().startswith(("http://", "https://"))):
            return "Website must start with http:// or https:// (max 200 characters)."
        if len(form["location"]) > 100:
            return "Location must be under 100 characters."
        if len(form["description"]) > 3000:
            return "Description must be under 3000 characters."
        return None
