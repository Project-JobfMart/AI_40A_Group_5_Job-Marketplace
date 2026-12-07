import secrets

from flask import Blueprint, abort, render_template, request, session

from app.auth import role_required
from app.controllers import company_profile_controller as controller

company_profile_bp = Blueprint("company_profile", __name__)


def _csrf_token():
    if "company_csrf" not in session:
        session["company_csrf"] = secrets.token_urlsafe(32)
    return session["company_csrf"]


@company_profile_bp.route("/employer/company-profile")
@role_required("employer")
def page():
    profile = controller.get_profile(session["user_id"])
    return render_template(
        "employer/company_profile.html",
        profile=profile,
        sizes=controller.SIZES,
        initials=controller.initials(profile["name"] if profile else ""),
        csrf=_csrf_token(),
    )


@company_profile_bp.route("/api/company-profile", methods=["PUT"])
@role_required("employer")
def save():
    sent = request.headers.get("X-CSRF-Token", "")
    expected = session.get("company_csrf", "")
    if not expected or not secrets.compare_digest(sent.encode(), expected.encode()):
        abort(400)

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return {"errors": {"form": "Invalid request."}}, 400

    clean, errors = controller.validate(data)
    if errors:
        return {"errors": errors}, 422

    profile = controller.save_profile(session["user_id"], clean)
    return {"profile": profile, "initials": controller.initials(profile["name"])}
