"""Matching orchestration, taxonomy/pair CSV import, and ablation evaluation controller (Stories 21, 23-28)."""

from typing import Any, Dict, List, Optional, Tuple

from flask import current_app

from app.matching.evaluate import parse_evaluation_pairs_csv, run_ablation_evaluation
from app.matching.explain import DEFAULT_WEIGHTS, evaluate_match, suggest_skill_guidance
from app.matching.semantic import SemanticSkillScorer
from app.matching.taxonomy import build_taxonomy_lookup, parse_taxonomy_csv
from app.models.admin_model import AdminModel
from app.models.application_model import ApplicationModel
from app.models.job_model import JobModel
from app.models.matching_model import MatchingModel
from app.models.profile_model import ProfileModel


class MatchingController:
    """Bridges database state to the decoupled app/matching package."""

    def __init__(self, db) -> None:
        self.db = db
        self.matching = MatchingModel(db)
        self.jobs = JobModel(db)
        self.profiles = ProfileModel(db)
        self.apps = ApplicationModel(db)
        self.admin = AdminModel(db)

    def _get_weights_and_scorer(self) -> Tuple[Dict[str, int], SemanticSkillScorer]:
        weights = dict(current_app.config.get("MATCH_WEIGHTS", DEFAULT_WEIGHTS))
        scorer = SemanticSkillScorer(
            model_name=current_app.config.get("SEMANTIC_MODEL_NAME", "all-MiniLM-L6-v2"),
            threshold=float(current_app.config.get("SEMANTIC_SIMILARITY_THRESHOLD", 0.55)),
        )
        return weights, scorer

    def score_seeker_against_job(
        self,
        user_id: int,
        job_id: int,
        mode: str = "hybrid",
        persist: bool = True,
    ) -> Optional[Dict[str, Any]]:
        candidate = self.matching.get_candidate_bundle(user_id)
        job = self.jobs.get_job_by_id(job_id)
        if not candidate or not job:
            return None

        weights, scorer = self._get_weights_and_scorer()
        relations = self.matching.list_taxonomy_relations()
        tax_lookup = build_taxonomy_lookup(relations)

        result = evaluate_match(
            candidate=candidate,
            job=job,
            weights=weights,
            mode=mode,
            taxonomy_lookup=tax_lookup,
            semantic_scorer=scorer,
        )
        if persist:
            self.matching.upsert_match_score(job_id, user_id, result)
        return result

    def score_jobs_for_seeker(
        self,
        user_id: int,
        jobs: List[Dict[str, Any]],
        mode: str = "hybrid",
    ) -> Dict[int, Dict[str, Any]]:
        candidate = self.matching.get_candidate_bundle(user_id)
        if not candidate or not jobs:
            return {}

        weights, scorer = self._get_weights_and_scorer()
        tax_lookup = build_taxonomy_lookup(self.matching.list_taxonomy_relations())

        scores: Dict[int, Dict[str, Any]] = {}
        for job in jobs:
            res = evaluate_match(
                candidate=candidate,
                job=job,
                weights=weights,
                mode=mode,
                taxonomy_lookup=tax_lookup,
                semantic_scorer=scorer,
            )
            jid = int(job["id"])
            self.matching.upsert_match_score(jid, user_id, res)
            scores[jid] = res
        return scores

    def rank_applicants_for_job(
        self,
        employer_user_id: int,
        job_id: int,
        mode: str = "hybrid",
    ) -> Tuple[Optional[Dict[str, Any]], List[Dict[str, Any]], Optional[str]]:
        company = self.profiles.get_company_by_owner(employer_user_id)
        job = self.jobs.get_job_by_id(job_id)
        if not company or not job or int(job["company_id"]) != int(company["id"]):
            return None, [], "Forbidden: you can only rank applicants for your own jobs."

        applicants = self.apps.list_job_applicants(job_id)
        weights, scorer = self._get_weights_and_scorer()
        tax_lookup = build_taxonomy_lookup(self.matching.list_taxonomy_relations())

        ranked: List[Dict[str, Any]] = []
        for app_row in applicants:
            uid = int(app_row["user_id"])
            candidate = self.matching.get_candidate_bundle(uid)
            if not candidate:
                continue
            app_row["skills"] = candidate["skills"]
            res = evaluate_match(
                candidate=candidate,
                job=job,
                weights=weights,
                mode=mode,
                taxonomy_lookup=tax_lookup,
                semantic_scorer=scorer,
            )
            self.matching.upsert_match_score(job_id, uid, res)
            app_row["match"] = res
            ranked.append(app_row)

        ranked.sort(key=lambda item: item["match"]["total"], reverse=True)
        return job, ranked, None

    def get_skill_guidance_for_seeker(
        self,
        user_id: int,
        mode: str = "hybrid",
    ) -> Dict[str, Any]:
        candidate = self.matching.get_candidate_bundle(user_id)
        if not candidate:
            return {"suggestions": [], "evaluated_jobs": 0}
        open_jobs, _ = self.jobs.search_jobs(page=1, per_page=50)
        weights, scorer = self._get_weights_and_scorer()
        tax_lookup = build_taxonomy_lookup(self.matching.list_taxonomy_relations())
        return suggest_skill_guidance(
            candidate=candidate,
            target_jobs=open_jobs,
            weights=weights,
            mode=mode,
            taxonomy_lookup=tax_lookup,
            semantic_scorer=scorer,
        )

    def import_taxonomy_csv(self, actor_id: int, csv_text: str) -> Tuple[bool, str, List[str]]:
        rows, errors = parse_taxonomy_csv(csv_text)
        if not rows:
            return False, "No valid ESCO/O*NET skill relations were found.", errors
        count = self.matching.upsert_taxonomy_relations(rows)
        self.admin.log_action(actor_id, "import_taxonomy_csv", "taxonomy_relations", f"rows={count}")
        return True, f"Imported {count} ESCO/O*NET skill relation(s).", errors

    def import_evaluation_pairs_csv(self, actor_id: int, csv_text: str) -> Tuple[bool, str, List[str]]:
        rows, errors = parse_evaluation_pairs_csv(csv_text)
        if not rows:
            return False, "No valid evaluation pairs found in CSV.", errors
        count = self.matching.upsert_evaluation_pairs(rows)
        self.admin.log_action(actor_id, "import_evaluation_pairs", "evaluation_pairs", f"rows={count}")
        return True, f"Imported {count} hand-labelled evaluation pair(s).", errors

    def run_evaluation_report(self) -> Dict[str, Any]:
        pairs = self.matching.list_evaluation_pairs()
        jobs_by_id = self.matching.get_all_jobs_for_matching()
        candidates_by_id = self.matching.get_all_candidates_for_matching()
        relations = self.matching.list_taxonomy_relations()
        weights, scorer = self._get_weights_and_scorer()
        return run_ablation_evaluation(
            pairs=pairs,
            jobs_by_id=jobs_by_id,
            candidates_by_id=candidates_by_id,
            weights=weights,
            taxonomy_relations=relations,
            semantic_scorer=scorer,
            ks=(3, 5, 10),
        )
