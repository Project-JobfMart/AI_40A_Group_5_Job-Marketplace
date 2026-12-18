import csv
import io
import math
from collections import defaultdict
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from app.matching.explain import evaluate_match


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
