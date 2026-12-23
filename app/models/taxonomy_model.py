from typing import Any, Dict, List

from app.database import Database
from app.models.base_model import BaseModel


class TaxonomyModel(BaseModel):
    """Stores imported skill-to-skill taxonomy relationships."""

    table_name = "skill_taxonomy"

    def __init__(self, db: Database) -> None:
        super().__init__(db)

    def list_relations(self) -> List[Dict[str, Any]]:
        return self.db.fetch_all(
            """
            SELECT source_skill, target_skill, relation_type, similarity_weight, source_standard
            FROM skill_taxonomy
            ORDER BY source_skill, target_skill
            """
        )

    def upsert_relation(self, relation: Dict[str, Any]) -> int:
        return self.db.execute(
            """
            INSERT INTO skill_taxonomy
            SELECT source_skill, target_skill, relation_type, similarity_weight, source_standardnbTO skill_taxonomy
                (source_skill, target_skill, relation_type, similarity_weight, source_standard)
            VALUES (%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                relation_type = VALUES(relation_type),
                similarity_weight = VALUES(similarity_weight)
            """,
            (
                relation["source_skill"],
                relation["target_skill"],
                relation["relation_type"],
                relation["similarity_weight"],
                relation["source_standard"],
            ),
        )
