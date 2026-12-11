from app.models.base_model import BaseModel


class Application(BaseModel):
    table_name = "applications"

    @classmethod
    def for_employer(cls, employer_id):
        return cls._fetch_all(
            "SELECT a.id, a.status, a.applied_at, a.status_updated_at, "
            "u.name AS applicant_name, j.title AS job_title "
            "FROM applications a "
            "JOIN jobs j ON j.id = a.job_id "
            "JOIN users u ON u.id = a.candidate_id "
            "WHERE j.employer_id = %s ORDER BY a.applied_at DESC",
            (employer_id,),
        )

    @classmethod
    def for_candidate(cls, candidate_id):
        return cls._fetch_all(
            "SELECT a.id, a.status, a.applied_at, a.status_updated_at, "
            "j.title AS job_title, c.company_name "
            "FROM applications a "
            "JOIN jobs j ON j.id = a.job_id "
            "LEFT JOIN company_profiles c ON c.user_id = j.employer_id "
            "WHERE a.candidate_id = %s ORDER BY a.applied_at DESC",
            (candidate_id,),
        )

    @classmethod
    def find_for_employer(cls, application_id, employer_id):
        # The employer_id check stops one employer changing another's applicants
        return cls._fetch_one(
            "SELECT a.id, a.status, a.status_updated_at FROM applications a "
            "JOIN jobs j ON j.id = a.job_id "
            "WHERE a.id = %s AND j.employer_id = %s",
            (application_id, employer_id),
        )

    @classmethod
    def change_status(cls, application_id, status, user_id):
        cls().db.update_application_status(application_id, status, user_id)
