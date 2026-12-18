import hmac

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from app.controllers.auth import verification_controller

verification_bp = Blueprint("verification", __name__)


def _require_csrf():
    token = request.form.get("csrf_token", "")
    if not token or not hmac.compare_digest(
        token.encode(), session["csrf_token"].encode()
    ):
        abort(403)


@verification_bp.route("/verify", methods=["GET", "POST"])
def page():
    email = session.get("verify_email")
    if not email:
        flash("Start registration to request a verification code.", "warning")
        return redirect(url_for("auth.login"))

    error = None
    status = 200
    if request.method == "POST":
        _require_csrf()
        error = verification_controller.consume_verification(
            email, request.form.get("code", "").strip()
        )
        if error:
            status = 422
        else:
            session.pop("verify_email", None)
            flash("Your email has been verified. You can now log in.", "success")
            return redirect(url_for("auth.login"))

    return render_template("auth/verification.html", email=email, error=error), status


@verification_bp.route("/verify/resend", methods=["GET", "POST"])
def resend():
    email = session.get("verify_email", "")
    if request.method == "POST":
        _require_csrf()
        email = request.form.get("email", "").strip().lower()
        error = verification_controller.start_verification(email)
        if error:
            flash(error, "warning")
        else:
            session["verify_email"] = email
            flash("If this account needs verification, a code has been sent.", "info")
        if session.get("verify_email"):
            return redirect(url_for("verification.page"))
        return redirect(url_for("auth.login"))

    return render_template("auth/resend_verification.html")
