"""
Company Controller - Company Profile (#9).
"""
from flask import flash, jsonify, render_template, request

from app.controllers.base_controller import BaseController
from app.models.company_profile import CompanyProfile


class CompanyController(BaseController):
    @staticmethod
    def _initials(name):
        parts = [p[0] for p in (name or "").split() if p]
        return "".join(parts[:2]).upper() or "CO"

    @staticmethod
    def _validate(payload):
        data = {
            "name": " ".join(str(payload.get("name", "")).split()),
            "industry": " ".join(str(payload.get("industry", "")).split()),
            "size": str(payload.get("size", "")).strip(),
            "location": " ".join(str(payload.get("location", "")).split()),
            "website": str(payload.get("website", "")).strip(),
            "description": str(payload.get("description", "")).strip(),
        }
        errors = {}
        if not 2 <= len(data["name"]) <= 150:
            errors["name"] = "Enter your company name (2 to 150 characters)."
        if not 2 <= len(data["industry"]) <= 100:
            errors["industry"] = "Enter your industry (2 to 100 characters)."
        if data["size"] not in CompanyProfile.SIZES:
            errors["size"] = "Select a valid company size."
        if not 2 <= len(data["location"]) <= 100:
            errors["location"] = "Enter your company location (2 to 100 characters)."
        if data["website"]:
            if len(data["website"]) > 200 or not data["website"].startswith(("http://", "https://")):
                errors["website"] = "Website must start with http:// or https://."
        if not 10 <= len(data["description"]) <= 2000:
            errors["description"] = "Enter a description (10 to 2000 characters)."
        return data, errors

    def company(self):
        user_id = self.get_current_user_id()
        if request.method == "POST":
            data, errors = self._validate(request.form)
            if errors:
                for msg in errors.values():
                    flash(msg, "danger")
                return render_template(
                    "employer/company_profile.html",
                    profile=data,
                    sizes=CompanyProfile.SIZES,
                    initials=self._initials(data["name"]),
                )
            CompanyProfile.upsert(user_id, data)
            return self.flash_and_redirect("Company profile saved.", "success", "company.company")

        profile = CompanyProfile.find_by_user(user_id)
        initials = self._initials(profile["name"] if profile else "")
        return render_template(
            "employer/company_profile.html",
            profile=profile,
            sizes=CompanyProfile.SIZES,
            initials=initials,
        )

    def api_save(self):
        user_id = self.get_current_user_id()
        payload = request.get_json(silent=True) or {}
        data, errors = self._validate(payload)
        if errors:
            return jsonify({"errors": errors}), 422

        CompanyProfile.upsert(user_id, data)
        saved = CompanyProfile.find_by_user(user_id) or data
        return jsonify({
            "profile": {
                "name": saved.get("name", ""),
                "industry": saved.get("industry") or "",
                "size": saved.get("size") or "",
                "location": saved.get("location") or "",
                "website": saved.get("website") or "",
                "description": saved.get("description") or "",
            },
            "initials": self._initials(saved.get("name", "")),
        }), 200
