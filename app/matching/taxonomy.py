import csv
import io
from typing import Any, Dict, List, Optional, Tuple


def _norm(value: str) -> str:
    return " ".join(value.strip().lower().split())


def parse_taxonomy_csv(csv_text: str) -> Tuple[List[Dict[str, Any]], List[str]]:
    required_columns = {
        "source_skill",
        "target_skill",
        "relation_type",
        "similarity_weight",
        "source_standard",
    }
    try:
        reader = csv.DictReader(io.StringIO(csv_text or ""))
        if not reader.fieldnames or not required_columns.issubset(reader.fieldnames):
            return [], ["CSV must include source_skill, target_skill, relation_type, similarity_weight, and source_standard."]

        relations = []
        errors = []
        for line_number, row in enumerate(reader, start=2):
            source = (row.get("source_skill") or "").strip()
            target = (row.get("target_skill") or "").strip()
            relation_type = (row.get("relation_type") or "").strip()
            standard = (row.get("source_standard") or "").strip()
            if not source or not target or not relation_type or not standard:
                errors.append(f"Row {line_number}: skill names, relation type, and source standard are required.")
                continue
            try:
                weight = float(row.get("similarity_weight", ""))
            except (TypeError, ValueError):
                errors.append(f"Row {line_number}: similarity_weight must be a number.")
                continue
            if not 0.0 <= weight <= 1.0:
                errors.append(f"Row {line_number}: similarity_weight must be between 0 and 1.")
                continue
            relations.append(
                {
                    "source_skill": source,
                    "target_skill": target,
                    "relation_type": relation_type,
                    "similarity_weight": weight,
                    "source_standard": standard,
                }
            )
        return relations, errors
    except csv.Error as exc:
        return [], [f"Invalid CSV: {exc}"]


def build_taxonomy_lookup(
    relations: List[Dict[str, Any]],
) -> Dict[str, List[Dict[str, Any]]]:
    graph: Dict[str, List[Dict[str, Any]]] = {}
    for relation in relations or []:
        source = _norm(str(relation.get("source_skill") or ""))
        target = _norm(str(relation.get("target_skill") or ""))
        if not source or not target or source == target:
            continue
        try:
            weight = float(relation.get("similarity_weight", 0.7))
        except (TypeError, ValueError):
            continue
        edge = {
            "relation_type": str(relation.get("relation_type") or "related_to"),
            "weight": min(0.9, max(0.1, weight)),
            "standard": str(relation.get("source_standard") or "ESCO"),
        }
        graph.setdefault(source, []).append(
            {**edge, "neighbor": target, "neighbor_display": relation.get("target_skill", target)}
        )
        graph.setdefault(target, []).append(
            {**edge, "neighbor": source, "neighbor_display": relation.get("source_skill", source)}
        )
    return graph


def best_taxonomy_match(
    required_skill: str,
    candidate_skills: List[str],
    taxonomy_lookup: Dict[str, List[Dict[str, Any]]],
) -> Optional[Tuple[str, float, str, str]]:
    required = _norm(required_skill)
    if not required or not taxonomy_lookup:
        return None
    candidates = {_norm(value): value for value in candidate_skills if _norm(value)}
    best = None
    for edge in taxonomy_lookup.get(required, []):
        candidate = candidates.get(edge["neighbor"])
        if candidate:
            result = (
                candidate,
                round(float(edge["weight"]), 3),
                edge["relation_type"],
                edge["standard"],
            )
            if best is None or result[1] > best[1]:
                best = result
    return best
