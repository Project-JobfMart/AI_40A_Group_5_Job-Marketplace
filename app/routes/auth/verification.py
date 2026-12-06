import re
import secrets

from flask import (
    Blueprint,
    abort,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app.controllers.auth import verification_controller as controller
from app.controllers.auth import verification_repository as repo

verification_bp = Blueprint("verification", __name__)


def _render_page(email, error=None, status=200):
    session.setdefault("verify_csrf", secrets.token_urlsafe(32))
    return render_template(
        "auth/verify_email.html",
        email=email,
        csrf=session["verify_csrf"],
        start_url=url_for("verification.start"),
        verify_url=url_for("verification.verify"),
        resend_url=url_for("verification.resend"),
        login_url=url_for("auth.login"),
        error=error,
    ), status


@verification_bp.before_request
def check_csrf():
    if request.method != "POST":
        return
    sent = request.headers.get("X-Verify-CSRF", "") or request.form.get("csrf", "")
    expected = session.get("verify_csrf", "")
    if not expected or not secrets.compare_digest(sent, expected):
        abort(400)


@verification_bp.route("/verify-email")
def page():
    email = session.get("verify_email")
    if email and not repo.find_by_email(email):
        session.pop("verify_email", None)
        email = None

    return _render_page(email)


@verification_bp.route("/verify-email/start", methods=["POST"])
def start():
    email = request.form.get("email", "").strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return _render_page(None, "Enter a valid email address.", 400)

    session["verify_email"] = email
    error = controller.start_verification(email)
    if error:
        return _render_page(email, error, 400)
    return redirect(url_for("verification.page"))


@verification_bp.route("/verify-email", methods=["POST"])
def verify():
    data = request.get_json(silent=True) or {}
    email = session.get("verify_email", "")
    error = controller.verify_code(email, str(data.get("code", "")))
    if error:
        return jsonify(error=error), 400

    session["verified_email"] = email
    session["email_verified"] = True
    session.pop("verify_email", None)
    return jsonify(verified=True)


@verification_bp.route("/resend-verification", methods=["POST"])
def resend():
    error = controller.resend_verification(session.get("verify_email", ""))
    if error:
        return jsonify(error=error), 429
    return jsonify(sent=True)
