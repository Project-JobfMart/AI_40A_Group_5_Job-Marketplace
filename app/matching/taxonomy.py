"""Level 3: ESCO / O*NET taxonomy relationship parser and lookup."""

import csv
import io
from typing import Any, Dict, List, Optional, Tuple


def _norm(text: str) -> str:
    return " ".join((text or "").strip().lower().split())


def parse_taxonomy_csv(csv_text: str) -> Tuple[List[Dict[str, Any]], List[str]]:
    """Parse and validate an ESCO/O*NET skill relation CSV uploaded by the user/team.

    Expected columns:
      source_skill, target_skill, relation_type, similarity_weight, source_standard
    """
    rows: List[Dict[str, Any]] = []
    errors: List[str] = []

    cleaned = (csv_text or "").strip()
    if not cleaned:
        return [], ["CSV content is empty."]

    reader = csv.DictReader(io.StringIO(cleaned))
    required_cols = {"source_skill", "target_skill"}
    if not reader.fieldnames or not required_cols.issubset({f.strip() for f in reader.fieldnames if f}):
        return [], [
            "Missing required CSV headers. Expected at least: source_skill,target_skill,relation_type,similarity_weight,source_standard"
        ]

    for idx, raw in enumerate(reader, start=2):
        src = (raw.get("source_skill") or "").strip()
        tgt = (raw.get("target_skill") or "").strip()
        rel_type = (raw.get("relation_type") or "related_to").strip()
        std = (raw.get("source_standard") or "ESCO").strip().upper()
        weight_raw = (raw.get("similarity_weight") or "0.70").strip()

        if not src or not tgt:
            errors.append(f"Row {idx}: source_skill and target_skill are required.")
            continue
        if _norm(src) == _norm(tgt):
            errors.append(f"Row {idx}: self-referential relation ignored ({src}).")
            continue
        try:
            weight = float(weight_raw)
        except ValueError:
            errors.append(f"Row {idx}: similarity_weight '{weight_raw}' is not a float.")
            continue
        if not (0.0 < weight <= 1.0):
            errors.append(f"Row {idx}: similarity_weight {weight} must be in (0, 1].")
            continue

        rows.append(
            {
                "source_skill": src,
                "target_skill": tgt,
                "relation_type": rel_type,
                "similarity_weight": round(weight, 2),
                "source_standard": std if std in {"ESCO", "ONET", "O*NET", "CUSTOM"} else "ESCO",
            }
        )

    return rows, errors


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
