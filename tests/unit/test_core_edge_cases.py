"""Unit tests for taxonomy CSV/graph matching, job deadlines, and login limiter."""

from datetime import datetime, timedelta

import pytest
from flask import Flask

from app import login_limiter
from app.matching.taxonomy import (
    best_taxonomy_match,
    build_taxonomy_lookup,
    parse_taxonomy_csv,
)
from app.models.job_model import NEPAL_TIME, is_expired


class TestTaxonomyHelpers:
    def test_parse_taxonomy_csv_valid_rows(self):
        csv_text = (
            "source_skill,target_skill,relation_type,similarity_weight,source_standard\n"
            "Flask,Django,related_framework,0.78,ESCO\n"
            "MySQL,PostgreSQL,equivalent_database,0.85,O*NET\n"
        )
        relations, errors = parse_taxonomy_csv(csv_text)
        assert errors == []
        assert len(relations) == 2
        assert relations[0]["source_skill"] == "Flask"
        assert relations[1]["similarity_weight"] == pytest.approx(0.85)

    def test_parse_taxonomy_csv_rejects_missing_headers(self):
        relations, errors = parse_taxonomy_csv("source_skill,target_skill\nFlask,Django\n")
        assert relations == []
        assert len(errors) == 1

    def test_parse_taxonomy_csv_rejects_empty_text(self):
        relations, errors = parse_taxonomy_csv("")
        assert relations == []
        assert errors

    @pytest.mark.parametrize("bad_weight", ["-0.1", "1.5", "not-a-number"])
    def test_parse_taxonomy_csv_rejects_invalid_weight(self, bad_weight):
        csv_text = (
            "source_skill,target_skill,relation_type,similarity_weight,source_standard\n"
            f"Python,Flask,related,{bad_weight},ESCO\n"
        )
        relations, errors = parse_taxonomy_csv(csv_text)
        assert relations == []
        assert len(errors) == 1

    def test_build_taxonomy_lookup_is_bidirectional_and_clamps_weights(self):
        graph = build_taxonomy_lookup(
            [
                {
                    "source_skill": "Flask",
                    "target_skill": "Django",
                    "relation_type": "related",
                    "similarity_weight": 0.99,
                    "source_standard": "ESCO",
                },
                {
                    "source_skill": "SQL",
                    "target_skill": "MySQL",
                    "relation_type": "broader",
                    "similarity_weight": 0.01,
                    "source_standard": "ESCO",
                },
            ]
        )
        assert graph["flask"][0]["neighbor"] == "django"
        assert graph["flask"][0]["weight"] == pytest.approx(0.9)
        assert graph["django"][0]["neighbor"] == "flask"
        assert graph["sql"][0]["weight"] == pytest.approx(0.1)

    def test_build_taxonomy_lookup_ignores_self_loops_and_blank_skills(self):
        graph = build_taxonomy_lookup(
            [
                {"source_skill": "Python", "target_skill": "python", "similarity_weight": 0.8},
                {"source_skill": "", "target_skill": "Flask", "similarity_weight": 0.8},
            ]
        )
        assert graph == {}

    def test_best_taxonomy_match_picks_highest_weight(self):
        graph = build_taxonomy_lookup(
            [
                {
                    "source_skill": "Flask",
                    "target_skill": "Django",
                    "relation_type": "related",
                    "similarity_weight": 0.70,
                    "source_standard": "ESCO",
                },
                {
                    "source_skill": "Flask",
                    "target_skill": "FastAPI",
                    "relation_type": "related",
                    "similarity_weight": 0.85,
                    "source_standard": "ESCO",
                },
            ]
        )
        match = best_taxonomy_match("Flask", ["Django", "FastAPI"], graph)
        assert match == ("FastAPI", 0.85, "related", "ESCO")

    def test_best_taxonomy_match_returns_none_when_no_match(self):
        graph = build_taxonomy_lookup(
            [
                {
                    "source_skill": "Flask",
                    "target_skill": "Django",
                    "relation_type": "related",
                    "similarity_weight": 0.75,
                    "source_standard": "ESCO",
                }
            ]
        )
        assert best_taxonomy_match("Flask", ["Photoshop"], graph) is None


class TestJobDeadlineExpiration:
    @pytest.mark.parametrize(
        "offset_days,expected",
        [
            (None, False),
            (-1, True),
            (0, False),
            (7, False),
        ],
    )
    def test_is_expired(self, offset_days, expected):
        if offset_days is None:
            deadline = None
        else:
            deadline = (datetime.now(NEPAL_TIME).date() + timedelta(days=offset_days)).isoformat()
        assert is_expired({"deadline": deadline}) is expected


class TestLoginLimiter:
    def _make_app(self):
        return Flask(__name__)

    def test_blocks_only_after_max_attempts(self):
        app = self._make_app()
        with app.app_context():
            for _ in range(login_limiter.MAX_ATTEMPTS - 1):
                login_limiter.record_failure("user@example.com")
                assert not login_limiter.is_blocked("user@example.com")
            login_limiter.record_failure("user@example.com")
            assert login_limiter.is_blocked("user@example.com")

    def test_clear_resets_blocked_key(self):
        app = self._make_app()
        with app.app_context():
            for _ in range(login_limiter.MAX_ATTEMPTS):
                login_limiter.record_failure("blocked@example.com")
            assert login_limiter.is_blocked("blocked@example.com")
            login_limiter.clear("blocked@example.com")
            assert not login_limiter.is_blocked("blocked@example.com")

    def test_expired_failures_do_not_block(self):
        app = self._make_app()
        with app.app_context():
            old_timestamp = 1.0
            app.extensions["login_failures"] = {
                "old@example.com": [old_timestamp] * login_limiter.MAX_ATTEMPTS
            }
            assert not login_limiter.is_blocked("old@example.com")
            assert "old@example.com" not in app.extensions["login_failures"]
