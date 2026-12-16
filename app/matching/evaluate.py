"""Repeatable IR evaluation (Precision@K, NDCG@K) and ablation runner for Story 28.

Strictly evaluates ONLY team-provided hand-labelled pairs. Never fabricates data.
"""

import csv
import io
import math
from collections import defaultdict
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from app.matching.explain import DEFAULT_WEIGHTS, evaluate_match
from app.matching.semantic import SemanticSkillScorer
from app.matching.taxonomy import build_taxonomy_lookup


def parse_evaluation_pairs_csv(csv_text: str) -> Tuple[List[Dict[str, Any]], List[str]]:
    """Parse and validate hand-labelled (job_id, candidate_user_id, relevance_label) CSV."""
    rows: List[Dict[str, Any]] = []
    errors: List[str] = []

    cleaned = (csv_text or "").strip()
    if not cleaned:
        return [], ["CSV content is empty."]

    reader = csv.DictReader(io.StringIO(cleaned))
    required_cols = {"job_id", "candidate_user_id", "relevance_label"}
    if not reader.fieldnames or not required_cols.issubset({f.strip() for f in reader.fieldnames if f}):
        return [], [
            "Missing required CSV headers. Expected: job_id,candidate_user_id,relevance_label,notes,labeled_by"
        ]

    for idx, raw in enumerate(reader, start=2):
        try:
            job_id = int((raw.get("job_id") or "").strip())
            cand_id = int((raw.get("candidate_user_id") or "").strip())
            rel = int((raw.get("relevance_label") or "").strip())
        except ValueError:
            errors.append(f"Row {idx}: job_id, candidate_user_id, and relevance_label must be integers.")
            continue

        if rel not in (0, 1, 2):
            errors.append(f"Row {idx}: relevance_label must be 0, 1, or 2 (got {rel}).")
            continue

        rows.append(
            {
                "job_id": job_id,
                "candidate_user_id": cand_id,
                "relevance_label": rel,
                "notes": (raw.get("notes") or "").strip()[:255],
                "labeled_by": (raw.get("labeled_by") or "Team").strip()[:120] or "Team",
            }
        )

    return rows, errors


def precision_at_k(ranked_relevances: Sequence[int], k: int) -> float:
    """Binary relevance precision@K (relevance >= 1 treated as relevant)."""
    if k <= 0 or not ranked_relevances:
        return 0.0
    top = list(ranked_relevances)[:k]
    hits = sum(1 for rel in top if rel >= 1)
    return round(hits / len(top), 4)


def dcg_at_k(relevances: Sequence[int], k: int) -> float:
    """Discounted Cumulative Gain at cutoff K using (2^rel - 1) / log2(rank + 1)."""
    total = 0.0
    for idx, rel in enumerate(list(relevances)[:k]):
        gain = (2 ** max(0, int(rel))) - 1
        discount = math.log2(idx + 2)
        total += gain / discount
    return total


def ndcg_at_k(ranked_relevances: Sequence[int], k: int) -> float:
    """Normalized Discounted Cumulative Gain at K in [0.0, 1.0]."""
    if k <= 0 or not ranked_relevances:
        return 0.0
    actual = dcg_at_k(ranked_relevances, k)
    ideal = dcg_at_k(sorted(ranked_relevances, reverse=True), k)
    if ideal <= 0.0:
        return 0.0
    return round(actual / ideal, 4)


def run_ablation_evaluation(
    pairs: List[Dict[str, Any]],
    jobs_by_id: Dict[int, Dict[str, Any]],
    candidates_by_id: Dict[int, Dict[str, Any]],
    weights: Optional[Dict[str, int]] = None,
    taxonomy_relations: Optional[List[Dict[str, Any]]] = None,
    semantic_scorer: Optional[SemanticSkillScorer] = None,
    ks: Iterable[int] = (3, 5, 10),
) -> Dict[str, Any]:
    """Run repeatable ablation study across rules, semantic, and hybrid modes.

    Strictly operates on imported team pairs; never generates synthetic labels.
    """
    if not pairs:
        return {
            "status": "waiting_for_data",
            "pair_count": 0,
            "job_count": 0,
            "message": (
                "No hand-labelled evaluation pairs have been imported yet. "
                "Upload your team's CSV of 200+ (job_id, candidate_user_id, relevance_label) pairs to compute Precision@K and NDCG@K."
            ),
            "modes": {},
        }

    grouped: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
    skipped_missing_entities = 0
    for pair in pairs:
        jid = int(pair["job_id"])
        cid = int(pair["candidate_user_id"])
        if jid in jobs_by_id and cid in candidates_by_id:
            grouped[jid].append(pair)
        else:
            skipped_missing_entities += 1

    if not grouped:
        return {
            "status": "waiting_for_data",
            "pair_count": len(pairs),
            "job_count": 0,
            "skipped_missing_entities": skipped_missing_entities,
            "message": "Imported pairs do not match existing job/candidate records in the database yet.",
            "modes": {},
        }

    k_list = [int(k) for k in ks if int(k) > 0]
    tax_lookup = build_taxonomy_lookup(taxonomy_relations or [])
    scorer = semantic_scorer or SemanticSkillScorer()
    w = weights or DEFAULT_WEIGHTS

    results_by_mode: Dict[str, Any] = {}
    for mode in ("rules", "semantic", "hybrid"):
        p_sums: Dict[int, float] = {k: 0.0 for k in k_list}
        n_sums: Dict[int, float] = {k: 0.0 for k in k_list}
        job_eval_count = 0

        for jid, job_pairs in grouped.items():
            job = jobs_by_id[jid]
            scored_rows = []
            for p in job_pairs:
                cand = candidates_by_id[int(p["candidate_user_id"])]
                match_out = evaluate_match(
                    candidate=cand,
                    job=job,
                    weights=w,
                    mode=mode,
                    taxonomy_lookup=tax_lookup,
                    semantic_scorer=scorer,
                )
                scored_rows.append((match_out["total"], int(p["relevance_label"])))

            scored_rows.sort(key=lambda item: item[0], reverse=True)
            ranked_rels = [rel for _, rel in scored_rows]
            job_eval_count += 1
            for k in k_list:
                p_sums[k] += precision_at_k(ranked_rels, k)
                n_sums[k] += ndcg_at_k(ranked_rels, k)

        results_by_mode[mode] = {
            f"precision@{k}": round(p_sums[k] / job_eval_count, 4) for k in k_list
        }
        results_by_mode[mode].update(
            {f"ndcg@{k}": round(n_sums[k] / job_eval_count, 4) for k in k_list}
        )

    return {
        "status": "ready",
        "pair_count": sum(len(v) for v in grouped.values()),
        "job_count": len(grouped),
        "skipped_missing_entities": skipped_missing_entities,
        "taxonomy_edge_count": len(taxonomy_relations or []),
        "semantic_backend": scorer.backend_name,
        "modes": results_by_mode,
    }
