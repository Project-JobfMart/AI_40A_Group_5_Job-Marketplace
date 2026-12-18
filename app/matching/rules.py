from typing import Any, Dict, List, Tuple


def normalize_text(value: Any) -> str:
    return " ".join(str(value or "").strip().lower().split())


def education_rank(education: Any) -> int:
    normalized = normalize_text(education)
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
    return next((rank for name, rank in levels.items() if name in normalized), 0)


def score_experience(candidate_years: Any, required_years: Any, weight: int) -> Tuple[int, str]:
    try:
        candidate_value = max(0.0, float(candidate_years or 0))
        required_value = max(0.0, float(required_years or 0))
    except (TypeError, ValueError):
        candidate_value, required_value = 0.0, 0.0
    if required_value == 0 or candidate_value >= required_value:
        return weight, "Experience requirement met."
    score = int(round(weight * candidate_value / required_value))
    return score, (
        f"Partial experience match: {candidate_value:g} of "
        f"{required_value:g} required experience years."
    )


def score_education(
    candidate_education: Any,
    required_education: Any,
    weight: int,
) -> Tuple[int, str]:
    required_rank = education_rank(required_education)
    candidate_rank = education_rank(candidate_education)
    if not required_rank:
        return weight, "No strict education requirement."
    if not candidate_rank:
        return 0, "Candidate education is missing."
    if candidate_rank >= required_rank:
        return weight, "Education requirement met."
    if candidate_rank == required_rank - 1:
        earned = int(round(weight * 0.6))
        return earned, "Candidate education is one level below the requirement."
    earned = int(round(weight * 0.25))
    return earned, "Candidate education is below the requirement."


def score_location(
    candidate_location: Any,
    job_location: Any,
    job_type: Any,
    remote_ok: Any,
    candidate_prefers_remote: Any,
    weight: int,
) -> Tuple[int, str]:
    candidate = normalize_text(candidate_location)
    location = normalize_text(job_location)
    job_kind = normalize_text(job_type)
    is_remote = bool(remote_ok) or location == "remote" or job_kind == "remote"

    if location == "remote" or job_kind == "remote":
        return weight, "Remote role is accessible from any location."
    if candidate and candidate == location:
        return weight, f"Exact location match ({job_location})."

    valley = {"kathmandu", "lalitpur", "bhaktapur"}
    if candidate in valley and location in valley:
        return int(round(weight * 0.85)), (
            f"Same Kathmandu Valley metro area ({candidate_location} / {job_location})."
        )
    if is_remote and candidate_prefers_remote:
        return int(round(weight * 0.9)), "Remote option matches the candidate's preference."
    if is_remote:
        return int(round(weight * 0.7)), "The role allows remote work."
    if not candidate:
        return 0, "Candidate location is not set."
    return int(round(weight * 0.2)), (
        f"Relocation or commute needed ({candidate_location} vs {job_location})."
    )


def score_preferences(
    preferences: Dict[str, Any],
    job: Dict[str, Any],
    weight: int,
) -> Tuple[int, str]:
    preferences = preferences if isinstance(preferences, dict) else {}
    preferred_types = [
        normalize_text(value)
        for value in (preferences.get("job_types") or [])
        if str(value).strip()
    ]
    job_type = normalize_text(job.get("type"))
    expected_salary = preferences.get("min_salary_npr", 0)
    job_salary = job.get("salary_min_npr", 0)
    remote_preferred = bool(preferences.get("remote_preferred", False))
    remote_available = (
        bool(job.get("remote_ok"))
        or job_type == "remote"
        or normalize_text(job.get("location")) == "remote"
    )

    checks: List[Tuple[str, float]] = []
    reasons: List[str] = []
    if preferred_types:
        if job_type in preferred_types:
            checks.append(("type", 1.0))
            reasons.append(f"preferred type ({job.get('type')})")
        else:
            checks.append(("type", 0.2))
            reasons.append(f"type mismatch ({job.get('type')})")
    else:
        checks.append(("type", 0.8))

    try:
        expected_salary = float(expected_salary or 0)
        job_salary = float(job_salary or 0)
    except (TypeError, ValueError):
        expected_salary, job_salary = 0.0, 0.0
    if expected_salary > 0 and job_salary > 0:
        if job_salary >= expected_salary:
            checks.append(("salary", 1.0))
            reasons.append("salary meets expectation")
        elif job_salary >= expected_salary * 0.8:
            checks.append(("salary", 0.6))
            reasons.append("salary slightly below expectation")
        else:
            checks.append(("salary", 0.15))
            reasons.append("salary below expectation")
    else:
        checks.append(("salary", 0.8))

    if remote_preferred:
        checks.append(("remote", 1.0 if remote_available else 0.35))
        reasons.append("supports remote" if remote_available else "on-site role")

    average = sum(value for _, value in checks) / len(checks)
    earned = int(round(weight * average))
    summary = ", ".join(reasons) if reasons else "No conflicting preferences."
    return earned, f"Preferences alignment ({earned}/{weight} pts): {summary}."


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
