"""Decoupled explainable job-candidate matching engine for Jobmart Nepal."""

from app.matching.explain import evaluate_match, suggest_skill_guidance, DEFAULT_WEIGHTS
from app.matching.semantic import SemanticSkillScorer
from app.matching.taxonomy import build_taxonomy_lookup, parse_taxonomy_csv
from app.matching.evaluate import (
    ndcg_at_k,
    parse_evaluation_pairs_csv,
    precision_at_k,
    run_ablation_evaluation,
)

__all__ = [
    "DEFAULT_WEIGHTS",
    "SemanticSkillScorer",
    "build_taxonomy_lookup",
    "evaluate_match",
    "ndcg_at_k",
    "parse_evaluation_pairs_csv",
    "parse_taxonomy_csv",
    "precision_at_k",
    "run_ablation_evaluation",
    "suggest_skill_guidance",
]
