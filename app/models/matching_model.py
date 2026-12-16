"""Matching scores, ESCO/O*NET taxonomy, and evaluation pair persistence (Stories 21-28)."""

import json
from typing import Any, Dict, List, Optional

from app.database import Database
from app.models.base_model import BaseModel
from app.models.job_model import JobModel
from app.models.profile_model import ProfileModel


class MatchingModel(BaseModel):
    """Persists match_scores, taxonomy_relations, and team evaluation_pairs."""

    table_name = "match_scores"

    def __init__(self, db: Database) -> None:
        super().__init__(db)
        self.profile_model = ProfileModel(db)
        self.job_model = JobModel(db)

    def upsert_match_score(self, job_id: int, user_id: int, result: Dict[str, Any]) -> None:
        exp_json = json.dumps(result.get("explanation") or {})
        self.db.execute(
            """
            INSERT INTO match_scores
                (job_id, user_id, total, skills, experience, education, location, preferences, explanation_json)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                total = VALUES(total),
                skills = VALUES(skills),
                experience = VALUES(experience),
                education = VALUES(education),
                location = VALUES(location),
                preferences = VALUES(preferences),
                explanation_json = VALUES(explanation_json)
            """,
            (
                int(job_id),
                int(user_id),
                int(result["total"]),
                int(result["skills"]),
                int(result["experience"]),
                int(result["education"]),
                int(result["location"]),
                int(result["preferences"]),
                exp_json,
            ),
        )

    @staticmethod
    def _decode_row(row: Dict[str, Any]) -> Dict[str, Any]:
        raw = row.get("explanation_json")
        if isinstance(raw, str) and raw.strip():
            try:
                row["explanation"] = json.loads(raw)
            except json.JSONDecodeError:
                row["explanation"] = {}
        elif isinstance(raw, dict):
            row["explanation"] = raw
        else:
            row["explanation"] = {}
        return row

    def get_match_score(self, job_id: int, user_id: int) -> Optional[Dict[str, Any]]:
        row = self.db.fetch_one(
            "SELECT * FROM match_scores WHERE job_id = %s AND user_id = %s",
            (int(job_id), int(user_id)),
        )
        return self._decode_row(row) if row else None

    def get_match_scores_for_user(self, user_id: int) -> Dict[int, Dict[str, Any]]:
        rows = self.db.fetch_all(
            "SELECT * FROM match_scores WHERE user_id = %s",
            (int(user_id),),
        )
        return {int(r["job_id"]): self._decode_row(r) for r in rows}

    def list_taxonomy_relations(self) -> List[Dict[str, Any]]:
        return self.db.fetch_all(
            """
            SELECT tr.id, s1.name AS source_skill, s2.name AS target_skill,
                   tr.relation_type, tr.similarity_weight, tr.source_standard
            FROM taxonomy_relations tr
            JOIN skills s1 ON s1.id = tr.source_skill_id
            JOIN skills s2 ON s2.id = tr.target_skill_id
            ORDER BY tr.id DESC
            """
        )

    def upsert_taxonomy_relations(self, rows: List[Dict[str, Any]]) -> int:
        count = 0
        for r in rows:
            src_id = self.profile_model.get_or_create_skill(r["source_skill"], category="Taxonomy")
            tgt_id = self.profile_model.get_or_create_skill(r["target_skill"], category="Taxonomy")
            self.db.execute(
                """
                INSERT INTO taxonomy_relations
                    (source_skill_id, target_skill_id, relation_type, similarity_weight, source_standard)
                VALUES (%s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    relation_type = VALUES(relation_type),
                    similarity_weight = VALUES(similarity_weight),
                    source_standard = VALUES(source_standard)
                """,
                (
                    src_id,
                    tgt_id,
                    r["relation_type"][:64],
                    float(r["similarity_weight"]),
                    r["source_standard"][:32],
                ),
            )
            count += 1
        return count

    def list_evaluation_pairs(self) -> List[Dict[str, Any]]:
        return self.db.fetch_all(
            """
            SELECT ep.id, ep.job_id, ep.candidate_user_id, ep.relevance_label,
                   ep.notes, ep.labeled_by, ep.created_at,
                   j.title AS job_title, u.name AS candidate_name
            FROM evaluation_pairs ep
            LEFT JOIN jobs j ON j.id = ep.job_id
            LEFT JOIN users u ON u.id = ep.candidate_user_id
            ORDER BY ep.id ASC
            """
        )

    def upsert_evaluation_pairs(self, rows: List[Dict[str, Any]]) -> int:
        count = 0
        for r in rows:
            self.db.execute(
                """
                INSERT INTO evaluation_pairs
                    (job_id, candidate_user_id, relevance_label, notes, labeled_by)
                VALUES (%s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    relevance_label = VALUES(relevance_label),
                    notes = VALUES(notes),
                    labeled_by = VALUES(labeled_by)
                """,
                (
                    int(r["job_id"]),
                    int(r["candidate_user_id"]),
                    int(r["relevance_label"]),
                    r.get("notes", "")[:255],
                    r.get("labeled_by", "Team")[:120],
                ),
            )
            count += 1
        return count

    def clear_evaluation_pairs(self) -> int:
        return self.db.execute("DELETE FROM evaluation_pairs")

    def get_candidate_bundle(self, user_id: int) -> Optional[Dict[str, Any]]:
        profile = self.profile_model.get_candidate_profile(user_id)
        if not profile:
            return None
        profile["skills"] = self.profile_model.get_candidate_skills(user_id)
        return profile

    def get_all_candidates_for_matching(self) -> Dict[int, Dict[str, Any]]:
        users = self.db.fetch_all("SELECT id FROM users WHERE role = 'seeker'")
        bundle: Dict[int, Dict[str, Any]] = {}
        for u in users:
            uid = int(u["id"])
            c = self.get_candidate_bundle(uid)
            if c:
                bundle[uid] = c
        return bundle

    def get_all_jobs_for_matching(self) -> Dict[int, Dict[str, Any]]:
        rows = self.db.fetch_all("SELECT id FROM jobs")
        bundle: Dict[int, Dict[str, Any]] = {}
        for row in rows:
            jid = int(row["id"])
            job = self.job_model.get_job_by_id(jid)
            if job:
                bundle[jid] = job
        return bundle
