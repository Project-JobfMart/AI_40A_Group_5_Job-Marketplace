"""Additional TDD unit tests for validation, scoring bounds, and CSV edge cases."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.matching.evaluate import parse_evaluation_pairs_csv
from app.matching.explain import DEFAULT_WEIGHTS, evaluate_match
from app.matching.rules import (
    score_education,
    score_experience,
    score_location,
    score_preferences,
)
from app.matching.semantic import SemanticSkillScorer
from app.matching.taxonomy import parse_taxonomy_csv


class TestValidationAndScoringBounds(unittest.TestCase):
    def test_default_weights_sum_to_100(self):
        self.assertEqual(sum(DEFAULT_WEIGHTS.values()), 100)

    def test_dimension_scorers_respect_weight_bounds(self):
        exp_s, exp_msg = score_experience(0, 4, 20)
        self.assertEqual(exp_s, 0)
        self.assertIn("Partial", exp_msg)

        edu_s, _ = score_education("Masters", "Bachelors", 15)
        self.assertEqual(edu_s, 15)

        loc_s, _ = score_location("Kathmandu", "Lalitpur", "Full-time", False, False, 15)
        self.assertGreater(loc_s, 10)

        pref_s, _ = score_preferences(
            {"job_types": ["Full-time"], "min_salary_npr": 40000, "remote_preferred": True},
            {"type": "Full-time", "salary_min_npr": 50000, "remote_ok": True, "location": "Kathmandu"},
            10,
        )
        self.assertEqual(pref_s, 10)

    def test_semantic_partial_credit_strictly_below_exact_1_0(self):
        scorer = SemanticSkillScorer(threshold=0.45, enable_transformer=False)
        hit = scorer.best_partial_match("Python3", ["Python", "Docker"])
        self.assertIsNotNone(hit)
        _, sim, credit = hit
        self.assertGreaterEqual(sim, 0.45)
        self.assertLessEqual(credit, 0.85)

    def test_taxonomy_csv_rejects_bad_weights_and_self_loops(self):
        csv_bad = (
            "source_skill,target_skill,relation_type,similarity_weight,source_standard\n"
            "Python,Python,same,0.9,ESCO\n"
            "Flask,Django,related,1.5,ESCO\n"
            "SQL,MySQL,related,0.8,ONET\n"
        )
        rows, errors = parse_taxonomy_csv(csv_bad)
        self.assertEqual(len(rows), 1)
        self.assertEqual(len(errors), 2)

    def test_evaluation_pairs_csv_rejects_invalid_relevance_labels(self):
        csv_bad = (
            "job_id,candidate_user_id,relevance_label,notes,labeled_by\n"
            "1,2,5,Out of range,Team\n"
            "abc,2,1,Bad ID,Team\n"
            "1,3,2,Valid,Team\n"
        )
        rows, errors = parse_evaluation_pairs_csv(csv_bad)
        self.assertEqual(len(rows), 1)
        self.assertEqual(len(errors), 2)

    def test_evaluate_match_total_clamped_0_to_100(self):
        res = evaluate_match(
            candidate={"skills": [], "experience_years": 0, "education": "", "location": "", "preferences": {}},
            job={"skills": [{"name": "Rust", "required": 1}], "min_experience": 5, "education": "PhD", "location": "Pokhara", "type": "Full-time"},
            mode="rules",
        )
        self.assertGreaterEqual(res["total"], 0)
        self.assertLessEqual(res["total"], 100)


if __name__ == "__main__":
    unittest.main()
