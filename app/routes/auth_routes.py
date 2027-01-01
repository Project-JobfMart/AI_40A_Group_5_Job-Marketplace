"""OOP AuthRouter Blueprint (Landing + Stories 1-6 HTML & JSON APIs)."""

from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app.controllers.auth_controller import AuthController, login_required
from app.models.job_model import JobModel, is_expired
from app.models.profile_model import ProfileModel


class AuthRouter:
    """Encapsulates public landing, authentication HTML routes, and JSON APIs."""

    def __init__(self) -> None:
        self.blueprint = Blueprint("auth", __name__)
        self._register_routes()

    def _db(self):
        return current_app.extensions["db"]

    def _register_routes(self) -> None:
        bp = self.blueprint
        # HTML routes
        bp.add_url_rule("/", view_func=self.landing, methods=["GET"])
        bp.add_url_rule("/companies", view_func=self.companies, methods=["GET"])
        bp.add_url_rule("/companies/<int:company_id>", view_func=self.company_detail, methods=["GET"])
        bp.add_url_rule("/about", view_func=self.about, methods=["GET"])
        bp.add_url_rule("/register", view_func=self.register, methods=["GET", "POST"])
        bp.add_url_rule("/verify/<token>", view_func=self.verify_email, methods=["GET"])
        bp.add_url_rule("/resend-verification", view_func=self.resend_verification, methods=["GET", "POST"])
        bp.add_url_rule("/login", view_func=self.login, methods=["GET", "POST"])
        bp.add_url_rule("/logout", view_func=self.logout, methods=["POST"])
        bp.add_url_rule("/forgot-password", view_func=self.forgot_password, methods=["GET", "POST"])
        bp.add_url_rule("/reset-password/<token>", view_func=self.reset_password, methods=["GET", "POST"])
        bp.add_url_rule("/change-password", view_func=self.change_password, methods=["GET", "POST"])
        bp.add_url_rule("/forbidden", view_func=self.forbidden_notice, methods=["GET"])

        # JSON APIs (Stories 1-6)
        bp.add_url_rule("/api/auth/session", view_func=self.api_session, methods=["GET"])
        bp.add_url_rule("/api/auth/register", view_func=self.api_register, methods=["POST"])
        bp.add_url_rule("/api/auth/verify/<token>", view_func=self.api_verify_email, methods=["GET"])
        bp.add_url_rule("/api/auth/login", view_func=self.api_login, methods=["POST"])
        bp.add_url_rule("/api/auth/logout", view_func=self.api_logout, methods=["POST"])
        bp.add_url_rule("/api/auth/forgot-password", view_func=self.api_forgot_password, methods=["POST"])
        bp.add_url_rule("/api/auth/reset-password/<token>", view_func=self.api_reset_password, methods=["POST"])
        bp.add_url_rule("/api/auth/change-password", view_func=self.api_change_password, methods=["POST"])

    def landing(self):
        user = getattr(g, "current_user", None)
        if user:
            return self._redirect_by_role(user["role"])

        jobs_model = JobModel(self._db())
        featured_jobs = jobs_model.get_featured_jobs(limit=6)
        locations = current_app.config.get("ALLOWED_LOCATIONS", [])
        return render_template(
            "landing.html",
            featured_jobs=featured_jobs,
            locations=locations,
        )
    def companies(self):
        jobs = JobModel(self._db()).get_featured_jobs(limit=100)
        grouped = {}
        for job in jobs:
            name = job.get("company_name")
            if not name:
                continue
            entry = grouped.setdefault(
                job["company_id"],
                {
                    "id": job["company_id"],
                    "name": name,
                    "location": job.get("company_location"),
                    "verified": job.get("company_verified"),
                    "roles": 0,
                },
            )
            entry["roles"] += 1
        return render_template(
            "companies.html",
            companies=sorted(grouped.values(), key=lambda c: c["name"]),
        )


    def company_detail(self, company_id: int):
        db = self._db()
        company = ProfileModel(db).get_company_by_id(company_id)
        if not company:
            return render_template("errors/404.html"), 404
        jobs = [
            job for job in JobModel(db).list_company_jobs(company_id)
            if job.get("status") == "open" and not is_expired(job)
        ]
        return render_template("company_detail.html", company=company, jobs=jobs)

    def about(self):
        return render_template("about.html")

    def register(self):
        if getattr(g, "current_user", None):
            return redirect(url_for("auth.landing"))
        if request.method == "POST":
            ctrl = AuthController(self._db())
            ok, msg, payload = ctrl.register(
                name=request.form.get("name", ""),
                email=request.form.get("email", ""),
                password=request.form.get("password", ""),
                role=request.form.get("role", "seeker"),
            )
            if ok:
                flash(msg, "success")
                return render_template(
                    "auth/verify.html",
                    verify_url=payload["verify_url"] if payload else None,
                    email=request.form.get("email", ""),
                )
            flash(msg, "error")
        return render_template("auth/register.html")

    def verify_email(self, token: str):
        ctrl = AuthController(self._db())
        ok, msg = ctrl.verify_email_token(token)
        if not ok:
            return render_template(
                "auth/verify.html",
                verification_error=msg,
            ), 400
        flash(msg, "success" if ok else "error")
        return redirect(url_for("auth.login"))

    def resend_verification(self):
        preview_url = None
        if request.method == "POST":
            msg, verify_url = AuthController(self._db()).resend_verification(
                request.form.get("email", ""))
            flash(msg, "success")
            if current_app.config.get("DEBUG", False):
                preview_url = verify_url
        return render_template("auth/resend.html", preview_url=preview_url)

    def login(self):
        if getattr(g, "current_user", None):
            return self._redirect_by_role(g.current_user["role"])

        if request.method == "POST":
            ctrl = AuthController(self._db())
            ok, msg, user = ctrl.login(
                email=request.form.get("email", ""),
                password=request.form.get("password", ""),
            )
            if ok and user:
                flash(msg, "success")
                next_url = request.args.get("next", "")
                if next_url and next_url.startswith("/") and not next_url.startswith(("//", "/\\")):
                    return redirect(next_url)
                return self._redirect_by_role(user["role"])
            flash(msg, "error")
        return render_template("auth/login.html")

    @staticmethod
    def _redirect_by_role(role: str):
        if role == "admin":
            return redirect(url_for("admin.dashboard"))

        if role == "employer":
            return redirect(url_for("jobs.employer_dashboard"))

        return redirect(url_for("jobs.list_jobs"))

    def logout(self):
        session.clear()
        flash("You have been signed out.", "success")
        return redirect(url_for("auth.login"))

    def forgot_password(self):
        reset_preview_url = None
        if request.method == "POST":
            ctrl = AuthController(self._db())
            ok, msg, raw_token = ctrl.request_password_reset(request.form.get("email", ""))
            flash(msg, "success" if ok else "error")
            if raw_token and current_app.config.get("DEBUG", False):
                reset_preview_url = url_for("auth.reset_password", token=raw_token)
        return render_template("auth/forgot_password.html", reset_preview_url=reset_preview_url)

    def reset_password(self, token: str):
        if request.method == "POST":
            ctrl = AuthController(self._db())
            ok, msg = ctrl.reset_password_with_token(
                raw_token=token,
                new_password=request.form.get("password", ""),
            )
            flash(msg, "success" if ok else "error")
            if ok:
                return redirect(url_for("auth.login"))
        return render_template("auth/reset_password.html", token=token)

    @login_required
    def change_password(self):
        if request.method == "POST":
            ctrl = AuthController(self._db())
            ok, msg = ctrl.change_password(
                user_id=int(g.current_user["id"]),
                old_password=request.form.get("old_password", ""),
                new_password=request.form.get("new_password", ""),
            )
            flash(msg, "success" if ok else "error")
            if ok:
                return redirect(url_for("auth.change_password"))
        return render_template("auth/change_password.html")

    def forbidden_notice(self):
        return render_template(
            "errors/403.html",
            message="Access restricted: your current role does not permit viewing this page.",
        ), 403

    # --- JSON API endpoints (Stories 1-6) ---

    def api_session(self):
        return jsonify({
            "user": getattr(g, "current_user", None),
            "csrf_token": session.get("_csrf_token"),
        })

    def api_register(self):
        payload = request.get_json(silent=True) or {}
        ctrl = AuthController(self._db())
        ok, msg, info = ctrl.register(
            name=payload.get("name", ""),
            email=payload.get("email", ""),
            password=payload.get("password", ""),
            role=payload.get("role", "seeker"),
        )
        if not ok:
            return jsonify({"ok": False, "error": msg}), 400
        resp = {"ok": True, "message": msg, "user_id": info["user_id"]}
        if current_app.config.get("DEBUG", False) or current_app.config.get("TESTING", False):
            resp["verify_token"] = info["verify_token"]
        return jsonify(resp), 201

    def api_verify_email(self, token: str):
        ctrl = AuthController(self._db())
        ok, msg = ctrl.verify_email_token(token)
        return jsonify({"ok": ok, "message": msg}), (200 if ok else 400)
   

    def api_login(self):
        payload = request.get_json(silent=True) or {}
        ctrl = AuthController(self._db())
        ok, msg, user = ctrl.login(
            email=payload.get("email", ""),
            password=payload.get("password", ""),
        )
        if not ok or not user:
            return jsonify({"ok": False, "error": msg}), 401
        return jsonify({
            "ok": True,
            "message": msg,
            "csrf_token": session.get("_csrf_token"),
            "user": {
                "id": user["id"],
                "name": user["name"],
                "email": user["email"],
                "role": user["role"],
            },
        })

    def api_logout(self):
        session.clear()
        return jsonify({"ok": True, "message": "Signed out."})

    def api_forgot_password(self):
        payload = request.get_json(silent=True) or {}
        ctrl = AuthController(self._db())
        ok, msg, raw_token = ctrl.request_password_reset(payload.get("email", ""))
        resp = {"ok": ok, "message": msg}
        if raw_token and (current_app.config.get("DEBUG", False) or current_app.config.get("TESTING", False)):
            resp["reset_token"] = raw_token
        return jsonify(resp)

    def api_reset_password(self, token: str):
        payload = request.get_json(silent=True) or {}
        ctrl = AuthController(self._db())
        ok, msg = ctrl.reset_password_with_token(token, payload.get("password", ""))
        return jsonify({"ok": ok, "message": msg}), (200 if ok else 400)

    @login_required
    def api_change_password(self):
        payload = request.get_json(silent=True) or {}
        ctrl = AuthController(self._db())
        ok, msg = ctrl.change_password(
            user_id=int(g.current_user["id"]),
            old_password=payload.get("old_password", ""),
            new_password=payload.get("new_password", ""),
        )
        return jsonify({"ok": ok, "message": msg}), (200 if ok else 400)
