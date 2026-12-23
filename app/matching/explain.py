"""Unified explainable match orchestration & skill guidance engine (Stories 21, 23, 24, 25)."""

from typing import Any, Dict, List, Optional

from app.matching.rules import (
    normalize_text,
    score_education,
    score_experience,
    score_location,
    score_preferences,
    score_skills_rules,
)
from app.matching.semantic import SemanticSkillScorer
from app.matching.taxonomy import best_taxonomy_match

DEFAULT_WEIGHTS = {
    "skills": 40,
    "experience": 20,
    "education": 15,
    "location": 15,
    "preferences": 10,
}


def _build_explanation(
    skill_score: int,
    exp_score: int,
    edu_score: int,
    loc_score: int,
    pref_score: int,
    active_mode: str,
    matched: List[Dict[str, Any]],
    partial: List[Dict[str, Any]],
    missing: List[Dict[str, Any]],
    w: Dict[str, Any],
    backend_used: str,
    skill_reason: str,
    exp_reason: str,
    edu_reason: str,
    loc_reason: str,
    pref_reason: str,
) -> Dict[str, Any]:
    total = max(0, min(100, skill_score + exp_score + edu_score + loc_score + pref_score))

    summary_parts = [f"Overall fit {total}/100 ({active_mode} mode)."]
    if matched:
        summary_parts.append(f"{len(matched)} exact skill(s) matched.")
    if partial:
        summary_parts.append(f"{len(partial)} skill(s) earned partial semantic/taxonomy credit.")
    if missing:
        required_missing_skills = [
            item["skill"] for item in missing if item.get("required")
        ]
        if required_missing_skills:
            summary_parts.append(
                "Missing required: "
                + ", ".join(required_missing_skills[:3])
                + "."
            )

    return {
        "total": total,
        "skills": skill_score,
        "experience": exp_score,
        "education": edu_score,
        "location": loc_score,
        "preferences": pref_score,
        "weights": w,
        "explanation": {
            "mode": active_mode,
            "semantic_backend": backend_used,
            "matched_skills": matched,
            "partial_skills": partial,
            "missing_skills": missing,
            "reasons": {
                "skills": skill_reason,
                "experience": exp_reason,
                "education": edu_reason,
                "location": loc_reason,
                "preferences": pref_reason,
                "summary": " ".join(summary_parts),
            },
        },
    }


def _score_skills_enhanced(
    cand_skills: List[Dict[str, Any]],
    job_skills: List[Dict[str, Any]],
    weight: int,
    use_taxonomy: bool,
    taxonomy_lookup: Dict[str, List[Dict[str, Any]]],
    semantic_scorer: SemanticSkillScorer,
):
    if not job_skills:
        return weight, [], [], [], "Job lists no required skills; full skill weight awarded."

    cand_by_norm = {
        normalize_text(s.get("name")): s
        for s in cand_skills
        if normalize_text(s.get("name"))
    }
    cand_names = [
        str(skill.get("name", "")).strip()
        for skill in cand_skills
        if str(skill.get("name", "")).strip()
    ]

    matched: List[Dict[str, Any]] = []
    partial: List[Dict[str, Any]] = []
    missing: List[Dict[str, Any]] = []
    total_importance = 0.0
    earned_importance = 0.0

    for js in job_skills:
        req_name = str(js.get("name", "")).strip()
        req_norm = normalize_text(req_name)
        if not req_norm:
            continue
        is_req = bool(js.get("required", 1))
        importance = 1.0 if is_req else 0.5
        total_importance += importance

        # 1. Exact check
        if req_norm in cand_by_norm:
            earned_importance += importance
            matched.append(
                {
                    "skill": req_name,
                    "candidate_skill": cand_by_norm[req_norm].get("name", req_name),
                    "match_type": "exact",
                    "credit": 1.0,
                    "required": is_req,
                }
            )
            continue

        # 2. Check taxonomy & semantic for best partial credit
        tax_hit = (
            best_taxonomy_match(req_name, cand_names, taxonomy_lookup)
            if use_taxonomy
            else None
        )
        sem_hit = semantic_scorer.best_partial_match(
            req_name,
            cand_names,
        )

        chosen: Optional[Dict[str, Any]] = None
        if tax_hit and (
            sem_hit is None
            or tax_hit[1] >= sem_hit[2]
        ):
            cand_disp, credit, rel_type, standard = tax_hit
            chosen = {
                "required_skill": req_name,
                "candidate_skill": cand_disp,
                "match_type": "taxonomy",
                "credit": credit,
                "similarity": credit,
                "relation_type": f"{standard}:{rel_type}",
                "required": is_req,
            }
        elif sem_hit:
            cand_disp, sim, credit = sem_hit
            chosen = {
                "required_skill": req_name,
                "candidate_skill": cand_disp,
                "match_type": "semantic",
                "credit": credit,
                "similarity": sim,
                "relation_type": "cosine_similarity",
                "required": is_req,
            }

        if chosen is not None:
            earned_importance += importance * chosen["credit"]
            partial.append(chosen)
        else:
            missing.append({"skill": req_name, "required": is_req})

    if total_importance == 0:
        return weight, [], [], [], "No valid job skills configured."

    score = int(
        round(weight * (earned_importance / total_importance))
    )
    reason = (
        f"{len(matched)} exact, {len(partial)} partial (semantic/taxonomy), "
        f"{len(missing)} missing out of {len(matched) + len(partial) + len(missing)} skills "
        f"({score}/{weight} pts)."
    )
    return score, matched, partial, missing, reason


def evaluate_match(
    candidate: Dict[str, Any],
    job: Dict[str, Any],
    weights: Optional[Dict[str, int]] = None,
    mode: str = "rules",
    taxonomy_lookup: Optional[Dict[str, List[Dict[str, Any]]]] = None,
    semantic_scorer: Optional[SemanticSkillScorer] = None,
) -> Dict[str, Any]:
    active_mode = mode if mode in {"rules", "semantic", "hybrid"} else "rules"
    selected_weights = {**DEFAULT_WEIGHTS, **(weights or {})}
    scorer = semantic_scorer or SemanticSkillScorer(enable_transformer=False)
    candidate_skills = candidate.get("skills") or []
    job_skills = job.get("skills") or []

    if active_mode == "rules":
        skill_score, matched, missing, skill_reason = score_skills_rules(
            candidate_skills, job_skills, selected_weights["skills"]
        )
        partial = []
    else:
        skill_score, matched, partial, missing, skill_reason = _score_skills_enhanced(
            candidate_skills,
            job_skills,
            selected_weights["skills"],
            active_mode == "hybrid",
            taxonomy_lookup or {},
            scorer,
        )

    experience, experience_reason = score_experience(
        candidate.get("experience_years"),
        job.get("min_experience"),
        selected_weights["experience"],
    )
    education, education_reason = score_education(
        candidate.get("education"),
        job.get("education"),
        selected_weights["education"],
    )
    location, location_reason = score_location(
        candidate.get("location"),
        job.get("location"),
        job.get("type"),
        job.get("remote_ok"),
        (candidate.get("preferences") or {}).get("remote_preferred", False),
        selected_weights["location"],
    )
    preferences, preferences_reason = score_preferences(
        candidate.get("preferences") or {},
        job,
        selected_weights["preferences"],
    )
    return _build_explanation(
        skill_score,
        experience,
        education,
        location,
        preferences,
        active_mode,
        matched,
        partial,
        missing,
        selected_weights,
        scorer.backend_name,
        skill_reason,
        experience_reason,
        education_reason,
        location_reason,
        preferences_reason,
    )


def suggest_skill_guidance(
    candidate: Dict[str, Any],
    target_jobs: List[Dict[str, Any]],
    mode: str = "rules",
    semantic_scorer: Optional[SemanticSkillScorer] = None,
) -> Dict[str, Any]:
    suggestions: Dict[str, int] = {}
    for job in target_jobs:
        result = evaluate_match(
            candidate,
            job,
            mode=mode,
            semantic_scorer=semantic_scorer,
        )
        for item in result["explanation"]["missing_skills"]:
            if item.get("required"):
                name = item["skill"]
                suggestions[name] = suggestions.get(name, 0) + 1
    ranked = [
        {"skill": name, "job_count": count}
        for name, count in sorted(suggestions.items(), key=lambda item: (-item[1], item[0].lower()))
    ]
    return {"suggestions": ranked, "evaluated_jobs": len(target_jobs)}

def suggest_skill_guidance(
    candidate: Dict[str, Any],
    target_jobs: List[Dict[str, Any]],
    weights: Optional[Dict[str, int]] = None,
    mode: str = "hybrid",
    taxonomy_lookup: Optional[Dict[str, List[Dict[str, Any]]]] = None,
    semantic_scorer: Optional[SemanticSkillScorer] = None,
    limit: int = 8,
) -> Dict[str, Any]:
    """Story 25: Suggest high-impact missing skills across target/open jobs."""
    if not target_jobs:
        return {"suggestions": [], "evaluated_jobs": 0}

    gap_map: Dict[str, Dict[str, Any]] = {}
    scorer = semantic_scorer or SemanticSkillScorer()

    for job in target_jobs:
        res = evaluate_match(
            candidate=candidate,
            job=job,
            weights=weights,
            mode=mode,
            taxonomy_lookup=taxonomy_lookup,
            semantic_scorer=scorer,
        )
        missing = res["explanation"]["missing_skills"]
        job_skill_count = max(1, len(job.get("skills") or []))
        per_skill_gain = round((weights or DEFAULT_WEIGHTS)["skills"] / job_skill_count, 1)

        for item in missing:
            key = normalize_text(item["skill"])
            if not key:
                continue
            entry = gap_map.setdefault(
                key,
                {
                    "skill": item["skill"],
                    "required_count": 0,
                    "optional_count": 0,
                    "sample_jobs": [],
                    "estimated_gain_sum": 0.0,
                },
            )
            if item.get("required"):
                entry["required_count"] += 1
                entry["estimated_gain_sum"] += per_skill_gain
            else:
                entry["optional_count"] += 1
                entry["estimated_gain_sum"] += per_skill_gain * 0.5
            title = job.get("title") or f"Job #{job.get('id')}"
            if title not in entry["sample_jobs"] and len(entry["sample_jobs"]) < 3:
                entry["sample_jobs"].append(title)

    ranked = sorted(
        gap_map.values(),
        key=lambda x: (x["required_count"], x["estimated_gain_sum"], x["optional_count"]),
        reverse=True,
    )[:limit]

    suggestions = [
        {
            "skill": row["skill"],
            "required_in_jobs": row["required_count"],
            "optional_in_jobs": row["optional_count"],
            "total_jobs": row["required_count"] + row["optional_count"],
            "avg_score_gain": round(
                row["estimated_gain_sum"] / max(1, row["required_count"] + row["optional_count"]),
                1,
            ),
            "sample_jobs": row["sample_jobs"],
        }
        for row in ranked
    ]
    return {"suggestions": suggestions, "evaluated_jobs": len(target_jobs)}