"""Unit tests for the decoupled explainable matching engine and IR evaluation metrics.

Compatible with both `python3 -m unittest` and `pytest`.
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.matching.evaluate import (
    ndcg_at_k,
    parse_evaluation_pairs_csv,
    precision_at_k,
    run_ablation_evaluation,
)
from app.matching.explain import DEFAULT_WEIGHTS, evaluate_match, suggest_skill_guidance
from app.matching.semantic import SemanticSkillScorer
from app.matching.taxonomy import build_taxonomy_lookup, parse_taxonomy_csv


class TestMatchingEngine(unittest.TestCase):
    def setUp(self):
        self.job = {
            "id": 101,
            "title": "Junior Python & Flask Engineer",
            "location": "Kathmandu",
            "type": "Full-time",
            "min_experience": 1,
            "education": "Bachelors",
            "salary_min_npr": 45000,
            "remote_ok": False,
            "skills": [
                {"name": "Python", "required": 1},
                {"name": "Flask", "required": 1},
                {"name": "PostgreSQL", "required": 1},
                {"name": "Docker", "required": 0},
            ],
        }
        self.strong_candidate = {
            "user_id": 1,
            "location": "Kathmandu",
            "experience_years": 2,
            "education": "Bachelors",
            "preferences": {
                "job_types": ["Full-time"],
                "min_salary_npr": 40000,
                "remote_preferred": False,
            },
            "skills": [
                {"name": "Python"},
                {"name": "Flask"},
                {"name": "PostgreSQL"},
                {"name": "Docker"},
            ],
        }
        self.partial_candidate = {
            "user_id": 2,
            "location": "Lalitpur",
            "experience_years": 0,
            "education": "Bachelors",
            "preferences": {
                "job_types": ["Full-time", "Internship"],
                "min_salary_npr": 35000,
                "remote_preferred": False,
            },
            "skills": [
                {"name": "Python"},
                {"name": "Django"},
                {"name": "MySQL"},
            ],
        }
        self.scorer = SemanticSkillScorer(threshold=0.45, enable_transformer=False)

    def test_rules_mode_gives_100_to_exact_candidate(self):
        res = evaluate_match(
            candidate=self.strong_candidate,
            job=self.job,
            weights=DEFAULT_WEIGHTS,
            mode="rules",
        )
        self.assertEqual(res["total"], 100)
        self.assertEqual(res["skills"], 40)
        self.assertEqual(res["experience"], 20)
        self.assertEqual(res["education"], 15)
        self.assertEqual(res["location"], 15)
        self.assertEqual(res["preferences"], 10)
        self.assertEqual(len(res["explanation"]["matched_skills"]), 4)
        self.assertEqual(len(res["explanation"]["missing_skills"]), 0)

    def test_taxonomy_and_semantic_award_partial_credit_in_hybrid_mode(self):
        csv_text = (
            "source_skill,target_skill,relation_type,similarity_weight,source_standard\n"
            "Flask,Django,same_framework_family,0.75,ESCO\n"
            "PostgreSQL,MySQL,relational_sql_sibling,0.80,ONET\n"
        )
        rows, errs = parse_taxonomy_csv(csv_text)
        self.assertEqual(errs, [])
        self.assertEqual(len(rows), 2)
        tax_lookup = build_taxonomy_lookup(rows)

        rules_res = evaluate_match(self.partial_candidate, self.job, mode="rules")
        hybrid_res = evaluate_match(
            self.partial_candidate,
            self.job,
            mode="hybrid",
            taxonomy_lookup=tax_lookup,
            semantic_scorer=self.scorer,
        )
        self.assertGreater(hybrid_res["skills"], rules_res["skills"])
        self.assertGreater(hybrid_res["total"], rules_res["total"])
        self.assertTrue(len(hybrid_res["explanation"]["partial_skills"]) >= 2)
        self.assertEqual(hybrid_res["explanation"]["matched_skills"][0]["skill"], "Python")

    def test_skill_guidance_ranks_missing_required_skills(self):
        guidance = suggest_skill_guidance(
            candidate=self.partial_candidate,
            target_jobs=[self.job],
            mode="rules",
            semantic_scorer=self.scorer,
        )
        missing_names = [s["skill"] for s in guidance["suggestions"]]
        self.assertIn("Flask", missing_names)
        self.assertIn("PostgreSQL", missing_names)
        self.assertEqual(guidance["evaluated_jobs"], 1)        

    def test_ir_metrics_precision_and_ndcg(self):
        revs = [2, 0, 1, 0]
        self.assertEqual(precision_at_k(revs, 3), round(2 / 3, 4))
        self.assertGreater(ndcg_at_k(revs, 4), 0.7)
        self.assertLessEqual(ndcg_at_k(revs, 4), 1.0)
        self.assertEqual(ndcg_at_k([0, 0, 0], 3), 0.0)

    def test_evaluation_never_fabricates_when_pairs_empty(self):
        report = run_ablation_evaluation(
            pairs=[],
            jobs_by_id={101: self.job},
            candidates_by_id={1: self.strong_candidate},
        )
        self.assertEqual(report["status"], "waiting_for_data")
        self.assertEqual(report["pair_count"], 0)
        self.assertEqual(report["modes"], {})

    def test_evaluation_ablation_computes_on_supplied_pairs(self):
        pair_csv = (
            "job_id,candidate_user_id,relevance_label,notes,labeled_by\n"
            "101,1,2,Exact fit,Group5\n"
            "101,2,1,Partial backend fit,Group5\n"
        )
        pairs, errs = parse_evaluation_pairs_csv(pair_csv)
        self.assertEqual(errs, [])
        tax_rows, _ = parse_taxonomy_csv(
            "source_skill,target_skill,relation_type,similarity_weight,source_standard\n"
            "Flask,Django,related,0.75,ESCO\n"
        )
        report = run_ablation_evaluation(
            pairs=pairs,
            jobs_by_id={101: self.job},
            candidates_by_id={1: self.strong_candidate, 2: self.partial_candidate},
            taxonomy_relations=tax_rows,
            semantic_scorer=self.scorer,
            ks=(1, 2),
        )
        self.assertEqual(report["status"], "ready")
        self.assertEqual(report["pair_count"], 2)
        self.assertEqual(report["modes"]["hybrid"]["ndcg@2"], 1.0)
        self.assertEqual(report["modes"]["rules"]["precision@1"], 1.0)


if __name__ == "__main__":
    unittest.main()
    def test_ir_metrics_precision_and_ndcg(self):
        revs = [2, 0, 1, 0]
        self.assertEqual(precision_at_k(revs, 3), round(2 / 3, 4))
        self.assertGreater(ndcg_at_k(revs, 4), 0.7)
        self.assertLessEqual(ndcg_at_k(revs, 4), 1.0)
        self.assertEqual(ndcg_at_k([0, 0, 0], 3), 0.0)

    def test_evaluation_never_fabricates_when_pairs_empty(self):
        report = run_ablation_evaluation(
            pairs=[],
            jobs_by_id={101: self.job},
            candidates_by_id={1: self.strong_candidate},
        )
        self.assertEqual(report["status"], "waiting_for_data")
        self.assertEqual(report["pair_count"], 0)
        self.assertEqual(report["modes"], {})

    def test_evaluation_ablation_computes_on_supplied_pairs(self):
        pair_csv = (
            "job_id,candidate_user_id,relevance_label,notes,labeled_by\n"
            "101,1,2,Exact fit,Group5\n"
            "101,2,1,Partial backend fit,Group5\n"
        )
        pairs, errs = parse_evaluation_pairs_csv(pair_csv)
        self.assertEqual(errs, [])
        tax_rows, _ = parse_taxonomy_csv(
            "source_skill,target_skill,relation_type,similarity_weight,source_standard\n"
            "Flask,Django,related,0.75,ESCO\n"
        )
        report = run_ablation_evaluation(
            pairs=pairs,
            jobs_by_id={101: self.job},
            candidates_by_id={1: self.strong_candidate, 2: self.partial_candidate},
            taxonomy_relations=tax_rows,
            semantic_scorer=self.scorer,
            ks=(1, 2),
        )
        self.assertEqual(report["status"], "ready")
        self.assertEqual(report["pair_count"], 2)
        self.assertEqual(report["modes"]["hybrid"]["ndcg@2"], 1.0)
        self.assertEqual(report["modes"]["rules"]["precision@1"], 1.0)