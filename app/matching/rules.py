from typing import Any, Dict, List, Tuple


def normalize_text(value: Any) -> str:
    return " ".join(str(value or "").strip().lower().split())


def score_skills_rules(
    candidate_skills: List[Dict[str, Any]],
    job_skills: List[Dict[str, Any]],
    weight: int,
) -> Tuple[int, List[Dict[str, Any]], List[Dict[str, Any]], str]:
    if not job_skills:
        return weight, [], [], "Job lists no required skills; full skill weight awarded."

    candidate_names = {
        normalize_text(skill.get("name")): skill.get("name", "")
        for skill in candidate_skills
        if normalize_text(skill.get("name"))
    }
    matched = []
    missing = []
    total_importance = 0.0
    earned_importance = 0.0
    for skill in job_skills:
        name = str(skill.get("name", "")).strip()
        normalized = normalize_text(name)
        if not normalized:
            continue
        required = bool(skill.get("required", 1))
        importance = 1.0 if required else 0.5
        total_importance += importance
        if normalized in candidate_names:
            earned_importance += importance
            matched.append(
                {
                    "skill": name,
                    "candidate_skill": candidate_names[normalized],
                    "match_type": "exact",
                    "credit": 1.0,
                    "required": required,
                }
            )
        else:
            missing.append({"skill": name, "required": required})

    if total_importance == 0:
        return weight, [], [], "No valid job skills configured."
    score = int(round(weight * earned_importance / total_importance))
    reason = (
        f"{len(matched)} exact, {len(missing)} missing out of "
        f"{len(matched) + len(missing)} skills ({score}/{weight} pts)."
    )
    return score, matched, missing, reason


def score_experience(candidate_years: Any, required_years: Any, weight: int) -> Tuple[int, str]:
    try:
        candidate_value = max(0.0, float(candidate_years or 0))
        required_value = max(0.0, float(required_years or 0))
    except (TypeError, ValueError):
        candidate_value, required_value = 0.0, 0.0
    if required_value == 0 or candidate_value >= required_value:
        return weight, "Experience requirement met."
    score = int(round(weight * candidate_value / required_value))
    return score, f"{candidate_value:g} of {required_value:g} required experience years."


def score_education(candidate_education: Any, required_education: Any, weight: int) -> Tuple[int, str]:
    required = normalize_text(required_education)
    candidate = normalize_text(candidate_education)
    if not required or not candidate or required == candidate:
        return weight, "Education requirement met."

    levels = {
        "high school": 1,
        "diploma": 2,
        "associate": 2,
        "bachelor": 3,
        "bachelors": 3,
        "undergraduate": 3,
        "master": 4,
        "masters": 4,
        "postgraduate": 4,
        "doctorate": 5,
        "phd": 5,
    }
    candidate_level = next((level for name, level in levels.items() if name in candidate), 0)
    required_level = next((level for name, level in levels.items() if name in required), 0)
    score = weight if candidate_level >= required_level and required_level else 0
    return score, "Education requirement met." if score else "Education requirement not met."


def score_location(
    candidate_location: Any,
    job_location: Any,
    remote_ok: Any,
    weight: int,
) -> Tuple[int, str]:
    if bool(remote_ok) or normalize_text(candidate_location) == normalize_text(job_location):
        return weight, "Location requirement met."
    if not normalize_text(candidate_location) or not normalize_text(job_location):
        return weight // 2, "Location information is incomplete."
    return weight // 2, "Candidate location differs from the job location."


def score_preferences(
    preferences: Dict[str, Any],
    job: Dict[str, Any],
    weight: int,
) -> Tuple[int, str]:
    preferences = preferences if isinstance(preferences, dict) else {}
    checks = []
    job_types = preferences.get("job_types") or []
    if job_types:
        checks.append(
            normalize_text(job.get("type")) in {normalize_text(value) for value in job_types}
        )
    minimum_salary = preferences.get("min_salary_npr")
    if minimum_salary not in (None, ""):
        try:
            checks.append(float(job.get("salary_min_npr") or 0) >= float(minimum_salary))
        except (TypeError, ValueError):
            checks.append(False)
    if preferences.get("remote_preferred"):
        checks.append(bool(job.get("remote_ok")))
    if not checks:
        return weight, "No restrictive job preferences."
    met = sum(checks)
    score = int(round(weight * met / len(checks)))
    return score, f"{met} of {len(checks)} job preferences met."
