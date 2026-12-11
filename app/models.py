from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
now = lambda: datetime.now(timezone.utc)


class CV(db.Model):
    user_id = db.Column(db.Integer, primary_key=True)  # one CV per job seeker
    filename = db.Column(db.String(255), nullable=False)
    stored_name = db.Column(db.String(64), nullable=False)
    size = db.Column(db.Integer, nullable=False)
    uploaded_at = db.Column(db.DateTime, default=now)


class Job(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    employer_id = db.Column(db.Integer, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    company = db.Column(db.String(200))
    city = db.Column(db.String(80))
    type = db.Column(db.String(30), default="Full-time")
    remote = db.Column(db.Boolean, default=False)
    skills = db.Column(db.Text, default="")
    description = db.Column(db.Text, default="")
    min_exp = db.Column(db.Integer, default=0)
    exp = db.Column(db.String(30))
    pay = db.Column(db.String(60))
    match = db.Column(db.Integer, default=0)  # placeholder for your AI score
    posted_at = db.Column(db.DateTime, default=now)


class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, nullable=False)
    job_id = db.Column(db.Integer, db.ForeignKey("job.id"), nullable=False)
    job = db.relationship(Job)
    __table_args__ = (db.UniqueConstraint("user_id", "job_id"),)
