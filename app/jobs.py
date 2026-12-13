from flask import Blueprint, jsonify, request, session
from .auth import role_required
from .models import db, now, Job, Application

bp = Blueprint("jobs", __name__, url_prefix="/api/jobs")


@bp.get("")
def search():
    query = Job.query
    q = request.args.get("q", "").strip()
    if q:
        query = query.filter(db.or_(*(
            col.icontains(q, autoescape=True)
            for col in (Job.title, Job.description, Job.skills))))
    return jsonify([{
        "id": j.id, "title": j.title, "company": j.company, "city": j.city,
        "type": j.type, "remote": j.remote, "skills": j.skills.split(","),
        "exp": j.exp, "min": j.min_exp, "pay": j.pay, "match": j.match,
        "days": (now().date() - j.posted_at.date()).days,
    } for j in query.all()])


@bp.post("/<int:job_id>/apply")
@role_required("seeker")
def apply(job_id):
    db.get_or_404(Job, job_id)
    key = {"user_id": session["user_id"], "job_id": job_id}
    if not Application.query.filter_by(**key).first():
        db.session.add(Application(**key))
        db.session.commit()
    return jsonify(applied=True), 201
