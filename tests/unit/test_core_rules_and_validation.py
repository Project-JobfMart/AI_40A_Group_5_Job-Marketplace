import unittest

from app.matching.explain import DEFAULT_WEIGHTS
from app.matching.rules import (
    score_education,
    score_experience,
    score_location,
    score_preferences,
)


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
