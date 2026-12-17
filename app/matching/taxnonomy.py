import csv
import io
from typing import Any, Dict, List, Optional, Tuple

def build_taxonomy_lookup(
    relations: List[Dict[str, Any]],
) -> Dict[str, List[Dict[str, Any]]]:
    """Build bidirectional skill adjacency map from imported taxonomy rows."""
    graph: Dict[str, List[Dict[str, Any]]] = {}
    for rel in relations or []:
        src = _norm(str(rel.get("source_skill") or ""))
        tgt = _norm(str(rel.get("target_skill") or ""))
        if not src or not tgt or src == tgt:
            continue
        weight = float(rel.get("similarity_weight", 0.7))
        rel_type = str(rel.get("relation_type", "related_to"))
        standard = str(rel.get("source_standard", "ESCO"))

        graph.setdefault(src, []).append(
            {
                "neighbor": tgt,
                "neighbor_display": rel.get("target_skill", tgt),
                "relation_type": rel_type,
                "weight": min(0.90, max(0.10, weight)),
                "standard": standard,
            }
        )
        graph.setdefault(tgt, []).append(
            {
                "neighbor": src,
                "neighbor_display": rel.get("source_skill", src),
                "relation_type": rel_type,
                "weight": min(0.90, max(0.10, weight)),
                "standard": standard,
            }
        )
    return graph


def best_taxonomy_match(
    required_skill: str,
    candidate_skills: List[str],
    taxonomy_lookup: Dict[str, List[Dict[str, Any]]],
) -> Optional[Tuple[str, float, str, str]]:
    """Find best ESCO/O*NET taxonomy edge between required_skill and candidate_skills.

    Returns (candidate_skill_display, credit, relation_type, standard) or None.
    """
    req_norm = _norm(required_skill)
    if not req_norm or not taxonomy_lookup:
        return None
    neighbors = taxonomy_lookup.get(req_norm, [])
    if not neighbors:
        return None

    cand_by_norm = {_norm(c): c for c in candidate_skills if _norm(c)}
    best: Optional[Tuple[str, float, str, str]] = None
    for edge in neighbors:
        cand_display = cand_by_norm.get(edge["neighbor"])
        if cand_display:
            credit = round(float(edge["weight"]), 3)
            if best is None or credit > best[1]:
                best = (cand_display, credit, edge["relation_type"], edge["standard"])
    return best