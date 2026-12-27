from typing import Any, Dict, List, Optional, Tuple

from app.database import Database
from app.matching.evaluate import parse_evaluation_pairs_csv, run_ablation_evaluation
from app.matching.explain import evaluate_match, suggest_skill_guidance
from app.matching.semantic import get_scorer
from app.matching.taxonomy import build_taxonomy_lookup, parse_taxonomy_csv
from app.models.application_model import ApplicationModel
from app.models.job_model import JobModel, is_expired
from app.models.profile_model import ProfileModel
from app.models.taxonomy_model import TaxonomyModel


class MatchingController:
    """Coordinates explainable matching, guidance, ranking, and evaluation."""

    def __init__(self, db) -> None:
        self.db = db
        self.jobs = JobModel(db)
        self.profiles = ProfileModel(db)
        self.applications = ApplicationModel(db)
        self.taxonomy = TaxonomyModel(db)
        self.matching = self
        self.persistent = isinstance(db, Database)
        if not self.persistent and not hasattr(self.db, "evaluation_pairs"):
            self.db.evaluation_pairs = []
        self.semantic_scorer = get_scorer()

    def list_taxonomy_relations(self) -> List[Dict[str, Any]]:
        return self.taxonomy.list_relations()

    def list_evaluation_pairs(self) -> List[Dict[str, Any]]:
        if self.persistent:
            return self.db.fetch_all(
                "SELECT job_id, candidate_user_id, relevance_label FROM evaluation_pairs")
        return list(getattr(self.db, "evaluation_pairs", []))

    def import_taxonomy_csv(
        self,
        actor_id: int,
        csv_text: str,
    ) -> Tuple[bool, str, List[str]]:
        del actor_id
        relations, errors = parse_taxonomy_csv(csv_text)
        if not csv_text.strip():
            return False, "No taxonomy CSV data was provided.", errors or ["No CSV data was provided."]
        if not relations:
            return False, "No valid taxonomy relationships were found.", errors
        for relation in relations:
            self.taxonomy.upsert_relation(relation)
        message = f"Imported {len(relations)} taxonomy relationship(s)."
        return True, message, errors

    def import_evaluation_pairs_csv(
        self,
        actor_id: int,
        csv_text: str,
    ) -> Tuple[bool, str, List[str]]:
        del actor_id
        pairs, errors = parse_evaluation_pairs_csv(csv_text)
        if not csv_text.strip():
            return False, "No evaluation pairs CSV data was provided.", errors or ["No CSV data was provided."]
        if not pairs:
            return False, "No valid evaluation pairs were found.", errors
        existing = self.list_evaluation_pairs()
        existing_keys = {(int(p["job_id"]), int(p["candidate_user_id"])) for p in existing}
        imported = 0
        for pair in pairs:
            key = (int(pair["job_id"]), int(pair["candidate_user_id"]))
            if key not in existing_keys:
                existing.append(pair)
                existing_keys.add(key)
                imported += 1
                if self.persistent:
                    self.db.execute(
                        "INSERT INTO evaluation_pairs (job_id, candidate_user_id, relevance_label) "
                        "VALUES (%s, %s, %s)",
                        (key[0], key[1], int(pair["relevance_label"])))
        if not self.persistent:
            self.db.evaluation_pairs = existing
        return True, f"Imported {imported} evaluation pair(s).", errors

    def score_seeker_against_job(
        self,
        user_id: int,
        job_id: int,
        mode: str = "rules",
    ) -> Optional[Dict[str, Any]]:
        candidate = self.profiles.get_candidate_profile(user_id)
        job = self.jobs.get_job_by_id(job_id)
        if not candidate or not job or job.get("status") != "open" or is_expired(job):
            return None
        candidate["skills"] = self.profiles.get_candidate_skills(user_id)
        taxonomy_lookup = build_taxonomy_lookup(self.taxonomy.list_relations())
        return evaluate_match(
            candidate,
            job,
            mode=mode,
            taxonomy_lookup=taxonomy_lookup,
            semantic_scorer=self.semantic_scorer,
        )

    def get_skill_guidance_for_seeker(
        self,
        user_id: int,
        mode: str = "rules",
    ) -> Dict[str, Any]:
        candidate = self.profiles.get_candidate_profile(user_id)
        if not candidate:
            return {"suggestions": [], "evaluated_jobs": 0}
        candidate["skills"] = self.profiles.get_candidate_skills(user_id)
        open_jobs, _ = self.jobs.search_jobs(per_page=50)
        taxonomy_lookup = build_taxonomy_lookup(self.taxonomy.list_relations())
        return suggest_skill_guidance(
            candidate,
            open_jobs,
            mode=mode,
            taxonomy_lookup=taxonomy_lookup,
            semantic_scorer=self.semantic_scorer,
        )

    def rank_applicants_for_job(
        self,
        employer_user_id: int,
        job_id: int,
        mode: str = "rules",
    ) -> Tuple[Optional[Dict[str, Any]], List[Dict[str, Any]], Optional[str]]:
        company = self.profiles.get_company_by_owner(employer_user_id)
        job = self.jobs.get_job_by_id(job_id)
        if not company or not job or int(job["company_id"]) != int(company["id"]):
            return None, [], "Forbidden: you can only rank applicants for your own jobs."

        taxonomy_lookup = build_taxonomy_lookup(self.taxonomy.list_relations())
        ranked = []
        for applicant in self.applications.list_job_applicants(job_id):
            candidate = self.profiles.get_candidate_profile(int(applicant["user_id"]))
            if not candidate:
                candidate = {
                    "user_id": applicant["user_id"],
                    "headline": applicant.get("headline") or "",
                    "education": applicant.get("education") or "Bachelors",
                    "experience_years": applicant.get("experience_years") or 0,
                    "location": applicant.get("location") or "Kathmandu",
                    "preferences": {"job_types": [], "min_salary_npr": 0, "remote_preferred": False},
                }
            candidate["skills"] = self.profiles.get_candidate_skills(int(applicant["user_id"]))
            match = evaluate_match(
                candidate,
                job,
                mode=mode,
                taxonomy_lookup=taxonomy_lookup,
                semantic_scorer=self.semantic_scorer,
            )
            ranked.append({
                "candidate_name": applicant.get("candidate_name"),
                "candidate_email": applicant.get("candidate_email"),
                "application_id": applicant["id"],
                "status": applicant.get("status"),
                "match": match,
            })
        ranked.sort(
            key=lambda row: (
                -row["match"]["total"],
                str(row["candidate_name"] or "").lower(),
            )
        )
        return job, ranked, None

    def run_evaluation_report(self) -> Dict[str, Any]:
        pairs = self.list_evaluation_pairs()
        jobs_by_id = {}
        candidates_by_id = {}
        if pairs:
            for pair in pairs:
                job_id = int(pair["job_id"])
                candidate_id = int(pair["candidate_user_id"])
                if job_id not in jobs_by_id:
                    job = self.jobs.get_job_by_id(job_id)
                    if job:
                        jobs_by_id[job_id] = job
                if candidate_id not in candidates_by_id:
                    candidate = self.profiles.get_candidate_profile(candidate_id)
                    if candidate:
                        candidate["skills"] = self.profiles.get_candidate_skills(candidate_id)
                        candidates_by_id[candidate_id] = candidate
        return run_ablation_evaluation(
            pairs=pairs,
            jobs_by_id=jobs_by_id,
            candidates_by_id=candidates_by_id,
            taxonomy_relations=self.taxonomy.list_relations(),
            semantic_scorer=self.semantic_scorer,
            ks=(3, 5, 10),
        )