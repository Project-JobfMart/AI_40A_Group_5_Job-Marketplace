import csv
import io
import math
from collections import defaultdict
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from app.matching.explain import DEFAULT_WEIGHTS, evaluate_match
from app.matching.semantic import SemanticSkillScorer
from app.matching.taxonomy import build_taxonomy_lookup


def parse_evaluation_pairs_csv(csv_text: str) -> Tuple[List[Dict[str, Any]], List[str]]:
    required_columns = {"job_id", "candidate_user_id", "relevance_label"}
    try:
        reader = csv.DictReader(io.StringIO(csv_text or ""))
        if not reader.fieldnames or not required_columns.issubset(reader.fieldnames):
            return [], ["CSV must include job_id, candidate_user_id, and relevance_label."]
        pairs = []
        errors = []
        for line_number, row in enumerate(reader, start=2):
            try:
                job_id = int(row["job_id"])
                candidate_id = int(row["candidate_user_id"])
                relevance = int(row["relevance_label"])
            except (TypeError, ValueError):
                errors.append(f"Row {line_number}: IDs and relevance_label must be integers.")
                continue
            if job_id <= 0 or candidate_id <= 0 or relevance < 0:
                errors.append(f"Row {line_number}: IDs must be positive and relevance_label cannot be negative.")
                continue
            pairs.append(
                {
                    "job_id": job_id,
                    "candidate_user_id": candidate_id,
                    "relevance_label": relevance,
                    "notes": row.get("notes", ""),
                    "labeled_by": row.get("labeled_by", ""),
                }
            )
        return pairs, errors
    except csv.Error as exc:
        return [], [f"Invalid CSV: {exc}"]


def precision_at_k(relevances: Sequence[float], k: int) -> float:
    if k <= 0:
        return 0.0
    top = list(relevances[:k])
    return round(sum(1 for relevance in top if relevance > 0) / k, 4)


def ndcg_at_k(relevances: Sequence[float], k: int) -> float:
    if k <= 0:
        return 0.0

    def dcg(values: Iterable[float]) -> float:
        return sum((2**relevance - 1) / math.log2(index + 2) for index, relevance in enumerate(values))

    actual = dcg(relevances[:k])
    ideal = dcg(sorted(relevances, reverse=True)[:k])
    return round(actual / ideal, 4) if ideal else 0.0


def run_ablation_evaluation(
    pairs: List[Dict[str, Any]],
    jobs_by_id: Dict[int, Dict[str, Any]],
    candidates_by_id: Dict[int, Dict[str, Any]],
    taxonomy_relations: Optional[List[Dict[str, Any]]] = None,
    semantic_scorer: Any = None,
    ks: Sequence[int] = (1, 3, 5),
) -> Dict[str, Any]:
    if not pairs:
        return {"status": "waiting_for_data", "pair_count": 0, "modes": {}}

    from app.matching.taxonomy import build_taxonomy_lookup
    from app.matching.semantic import SemanticSkillScorer

    taxonomy_lookup = build_taxonomy_lookup(taxonomy_relations or [])
    scorer = semantic_scorer or SemanticSkillScorer(enable_transformer=False)
    grouped = defaultdict(list)
    for pair in pairs:
        grouped[pair["job_id"]].append(pair)

    modes = {}
    for mode in ("rules", "semantic", "hybrid"):
        ranked_relevances = []
        for job_id, job_pairs in grouped.items():
            job = jobs_by_id.get(job_id)
            if job is None:
                continue
            scored = []
            for pair in job_pairs:
                candidate = candidates_by_id.get(pair["candidate_user_id"])
                if candidate is None:
                    continue
                result = evaluate_match(
                    candidate,
                    job,
                    mode=mode,
                    taxonomy_lookup=taxonomy_lookup,
                    semantic_scorer=scorer,
                )
                scored.append((result["total"], pair["relevance_label"]))
            ranked_relevances.extend(
                relevance for _, relevance in sorted(scored, key=lambda item: item[0], reverse=True)
            )
        metrics = {}
        for k in ks:
            metrics[f"precision@{k}"] = precision_at_k(ranked_relevances, k)
            metrics[f"ndcg@{k}"] = ndcg_at_k(ranked_relevances, k)
        modes[mode] = metrics
    return {"status": "ready", "pair_count": len(pairs), "modes": modes}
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