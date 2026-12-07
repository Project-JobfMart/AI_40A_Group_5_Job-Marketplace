"""Skills routes - User Story 8: Skills Management (AAKASH BARAL).

Job seekers manage their own skills at /job-seeker/skills.
Register with:  app.register_blueprint(skills_bp)  (see docs/06_Implementation_Notes.md)
"""
from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    url_for,
)

from app.auth import role_required
from app.controllers.skill_controller import SkillController
from app.models.skill import Skill

skills_bp = Blueprint("skills", __name__, url_prefix="/job-seeker/skills")


@skills_bp.before_request
def _ensure_skills_table():
    """Create the skills table once per app instance."""
    if not current_app.extensions.get("skills_table_ready"):
        Skill.ensure_table()
        current_app.extensions["skills_table_ready"] = True


def _finish(result):
    ok, message = result
    flash(message, "success" if ok else "error")
    return redirect(url_for("skills.skills_page"))


@skills_bp.route("", methods=["GET"])
@role_required("job_seeker")
def skills_page():
    return render_template(
        "skills/skills.html",
        skills=SkillController().list_skills(),
        levels=Skill.LEVELS,
        max_skills=Skill.MAX_PER_USER,
    )


@skills_bp.route("/add", methods=["POST"])
@role_required("job_seeker")
def add_skill():
    return _finish(SkillController().add())


@skills_bp.route("/<int:skill_id>/edit", methods=["POST"])
@role_required("job_seeker")
def edit_skill(skill_id):
    return _finish(SkillController().edit(skill_id))


@skills_bp.route("/<int:skill_id>/delete", methods=["POST"])
@role_required("job_seeker")
def delete_skill(skill_id):
    return _finish(SkillController().delete(skill_id))
