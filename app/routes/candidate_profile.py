import secrets

from flask import Blueprint, abort, render_template, request, session

from app.auth import role_required
from app.controllers import candidate_profile_controller as controller

candidate_profile_bp = Blueprint("candidate_profile", __name__)

PROFILE_FIELDS = ("headline", "education", "experience", "location", "preferences")


def _csrf_token():
    if "candidate_csrf" not in session:
        session["candidate_csrf"] = secrets.token_urlsafe(32)
    return session["candidate_csrf"]


@candidate_profile_bp.route("/job-seeker/candidate-profile")
@role_required("job_seeker")
def page():
    profile = controller.get_candidate_for_user(session["user_id"])
    if profile is None:
        profile = {field: "" for field in PROFILE_FIELDS}
    return render_template(
        "seeker/candidate_profile.html",
        profile=profile,
        csrf=_csrf_token(),
    )


@candidate_profile_bp.route("/api/candidate-profile", methods=["PUT"])
@role_required("job_seeker")
def save():
    sent = request.headers.get("X-CSRF-Token", "")
    expected = session.get("candidate_csrf", "")
    if not expected or not secrets.compare_digest(sent.encode(), expected.encode()):
        abort(400)

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return {"errors": {"form": "Invalid request."}}, 400

    profile, errors = controller.save_candidate_for_user(session["user_id"], data)
    if errors:
        return {"errors": errors}, 422

    return {
        "profile": profile,
        "completeness": controller.calculate_completeness(profile),
    }
