from datetime import datetime
from app.database import db  # assumed: Flask-SQLAlchemy instance


class CandidateProfile(db.Model):
    __tablename__ = "candidate_profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    data = db.Column(db.JSON, nullable=False, default=dict)  # headline, location, experience, education, skills, prefs
    completeness = db.Column(db.Integer, default=0)
    cv_stored = db.Column(db.String(255))
    cv_name = db.Column(db.String(255))
    cv_size = db.Column(db.Integer)
    cv_uploaded_at = db.Column(db.DateTime)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)