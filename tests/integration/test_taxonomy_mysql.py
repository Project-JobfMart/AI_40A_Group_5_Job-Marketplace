import os
import uuid

import pytest

from app.controllers.matching_controller import MatchingController
from app.database import Database
from app.matching.explain import evaluate_match
from app.matching.semantic import SemanticSkillScorer
from app.matching.taxonomy import build_taxonomy_lookup


@pytest.fixture
def mysql_test_database():
    required = ("TEST_MYSQL_HOST", "TEST_MYSQL_USER", "TEST_MYSQL_DATABASE")
    missing = [key for key in required if not os.environ.get(key)]
    if missing:
        pytest.skip(
            "MySQL integration test skipped; configure dedicated test database "
            f"settings: {', '.join(required)}."
        )

    database_name = os.environ["TEST_MYSQL_DATABASE"]
    is_test_database = (
        database_name.lower().startswith("test_")
        or database_name.lower().endswith("_test")
    )
    if not is_test_database:
        pytest.fail(
            "TEST_MYSQL_DATABASE must start with 'test_' or end with '_test'; "
            "refusing to connect to a non-test database."
        )

    database = Database(
        host=os.environ["TEST_MYSQL_HOST"],
        port=int(os.environ.get("TEST_MYSQL_PORT", "3306")),
        user=os.environ["TEST_MYSQL_USER"],
        password=os.environ.get("TEST_MYSQL_PASSWORD", ""),
        database=database_name,
    )
    selected = database.fetch_one("SELECT DATABASE() AS database_name")
    assert selected and selected["database_name"] == database_name
    return database


def test_mysql_taxonomy_csv_upsert_and_hybrid_partial_credit(mysql_test_database):
    controller = MatchingController(mysql_test_database)
    source_skill = f"Required_{uuid.uuid4().hex}"
    target_skill = f"Candidate_{uuid.uuid4().hex}"
    csv_template = (
        "source_skill,target_skill,relation_type,similarity_weight,source_standard\n"
        "{source},{target},{relation},{weight},ESCO\n"
    )

    first_csv = csv_template.format(
        source=source_skill,
        target=target_skill,
        relation="related_skill",
        weight="0.65",
    )
    updated_csv = csv_template.format(
        source=source_skill,
        target=target_skill,
        relation="updated_related_skill",
        weight="0.80",
    )

    try:
        ok, _, errors = controller.import_taxonomy_csv(0, first_csv)
        assert ok
        assert errors == []

        ok, _, errors = controller.import_taxonomy_csv(0, updated_csv)
        assert ok
        assert errors == []

        relations = [
            row for row in controller.list_taxonomy_relations()
            if row["source_skill"] == source_skill and row["target_skill"] == target_skill
        ]
        assert len(relations) == 1
        assert relations[0]["relation_type"] == "updated_related_skill"
        assert float(relations[0]["similarity_weight"]) == pytest.approx(0.80)

        result = evaluate_match(
            candidate={"skills": [{"name": target_skill}]},
            job={"skills": [{"name": source_skill, "required": 1}]},
            mode="hybrid",
            taxonomy_lookup=build_taxonomy_lookup(relations),
            semantic_scorer=SemanticSkillScorer(enable_transformer=False),
        )
        partial = result["explanation"]["partial_skills"]
        assert len(partial) == 1
        assert partial[0]["match_type"] == "taxonomy"
        assert partial[0]["credit"] == pytest.approx(0.80)
    finally:
        mysql_test_database.execute(
            "DELETE FROM skill_taxonomy WHERE source_skill = %s AND target_skill = %s",
            (source_skill, target_skill),
        )
