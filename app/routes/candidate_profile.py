from functools import wraps

from flask import Blueprint, abort, jsonify, render_template, request, send_from_directory
from flask_login import current_user, login_required  # assumed: Flask-Login

from app.controllers.candidate_profile_controller import CandidateProfileController as C

bp = Blueprint("seeker", __name__, url_prefix="/seeker")


def seeker_only(f):
    @wraps(f)
    def wrapper(*a, **k):
        if getattr(current_user, "role", None) != "seeker":  # adjust to how your User stores roles
            abort(403)
        return f(*a, **k)
    return wrapper


@bp.route("/profile")
@login_required
@seeker_only
def my_profile():
    return render_template("seeker/my_profile.html", profile=C.to_dict(C.get_or_create(current_user), current_user))


@bp.route("/api/profile", methods=["GET", "PUT"])
@login_required
@seeker_only
def api_profile():
    if request.method == "GET":
        return jsonify(C.to_dict(C.get_or_create(current_user), current_user))
    profile, errors = C.save(current_user, request.get_json(silent=True))
    if errors:
        return jsonify(errors=errors), 422
    return jsonify(profile=profile)


@bp.route("/api/profile/cv", methods=["POST"])
@login_required
@seeker_only
def api_cv():
    profile, error = C.save_cv(current_user, request.files.get("cv"))
    if error:
        return jsonify(error=error), 400
    return jsonify(cv=profile["cv"], completeness=profile["completeness"])


@bp.route("/profile/cv")
@login_required
@seeker_only
def download_cv():
    p = C.get_or_create(current_user)
    if not p.cv_stored:
        abort(404)
    return send_from_directory(C.cv_dir(), p.cv_stored, as_attachment=True, download_name=p.cv_name)