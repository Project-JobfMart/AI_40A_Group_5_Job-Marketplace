"""Level 1: Rule-based baseline scoring across 5 weighted dimensions."""

from typing import Any, Dict, List, Optional, Tuple

EDUCATION_LEVELS: Dict[str, int] = {
    "high school": 1,
    "plus two": 1,
    "+2": 1,
    "diploma": 2,
    "bachelors": 3,
    "bachelor": 3,
    "bachelor's": 3,
    "bsc": 3,
    "bit": 3,
    "bca": 3,
    "be": 3,
    "masters": 4,
    "master": 4,
    "master's": 4,
    "msc": 4,
    "phd": 5,
    "doctorate": 5,
}


def normalize_text(value: Any) -> str:
    """Lowercase and collapse extra whitespace for deterministic comparison."""
    return " ".join(str(value or "").strip().lower().split())


def education_rank(label: Any) -> int:
    """Map an education string to an ordinal rank (1..5), defaulting to 3 (Bachelors)."""
    cleaned = normalize_text(label)
    if not cleaned:
        return 0
    if cleaned in EDUCATION_LEVELS:
        return EDUCATION_LEVELS[cleaned]
    for key, rank in EDUCATION_LEVELS.items():
        if key in cleaned:
            return rank
    return 3


def score_experience(
    candidate_years: int,
    min_required_years: int,
    weight: int,
) -> Tuple[int, str]:
    """Score experience dimension (0..weight) with readable explanation."""
    cand = max(0, int(candidate_years or 0))
    req = max(0, int(min_required_years or 0))
    if req == 0:
        return weight, f"Entry-level role (0+ yrs required); candidate has {cand} yr(s)."
    if cand >= req:
        return weight, f"Meets experience requirement ({cand} yr(s) >= {req} yr(s) required)."
    ratio = cand / req
    earned = int(round(weight * ratio))
    return earned, (
        f"Partial experience match: {cand} yr(s) vs {req} yr(s) required "
        f"({earned}/{weight} pts)."
    )


def score_education(
    candidate_edu: str,
    job_edu: str,
    weight: int,
) -> Tuple[int, str]:
    """Score education level against job requirement (0..weight)."""
    cand_rank = education_rank(candidate_edu)
    req_rank = education_rank(job_edu)
    if req_rank == 0:
        return weight, f"No strict degree threshold; candidate has {candidate_edu or 'unspecified'}."
    if cand_rank == 0:
        return 0, f"Candidate education missing (requires {job_edu})."
    if cand_rank >= req_rank:
        return weight, f"Meets education requirement ({candidate_edu} >= {job_edu})."
    if cand_rank == req_rank - 1:
        earned = int(round(weight * 0.6))
        return earned, f"One tier below preferred education ({candidate_edu} vs {job_edu})."
    earned = int(round(weight * 0.25))
    return earned, f"Below target education ({candidate_edu} vs {job_edu})."


def score_location(
    candidate_location: str,
    job_location: str,
    job_type: str,
    remote_ok: bool,
    candidate_prefers_remote: bool,
    weight: int,
) -> Tuple[int, str]:
    """Score geographic compatibility and remote work alignment (0..weight)."""
    c_loc = normalize_text(candidate_location)
    j_loc = normalize_text(job_location)
    j_type = normalize_text(job_type)

    is_remote_job = bool(remote_ok) or j_loc == "remote" or j_type == "remote"
    if j_loc == "remote" or j_type == "remote":
        return weight, "Remote role accessible from any location in Nepal."
    if c_loc and j_loc and c_loc == j_loc:
        return weight, f"Exact location match ({job_location})."
    # Kathmandu Valley cities commute cleanly
    valley = {"kathmandu", "lalitpur", "bhaktapur"}
    if c_loc in valley and j_loc in valley:
        earned = int(round(weight * 0.85))
        return earned, f"Same Kathmandu Valley metro area ({candidate_location} / {job_location})."
    if is_remote_job and candidate_prefers_remote:
        earned = int(round(weight * 0.9))
        return earned, f"Remote-friendly option matches remote preference for {job_location}."
    if is_remote_job:
        earned = int(round(weight * 0.7))
        return earned, f"Role in {job_location} allows remote arrangement."
    if not c_loc:
        return 0, f"Candidate location not set (job is in {job_location})."
    earned = int(round(weight * 0.2))
    return earned, f"Relocation or commute needed ({candidate_location} vs {job_location})."


def score_preferences(
    candidate_prefs: Dict[str, Any],
    job: Dict[str, Any],
    weight: int,
) -> Tuple[int, str]:
    """Score job type, remote preference, and expected salary alignment (0..weight)."""
    prefs = candidate_prefs or {}
    preferred_types = [normalize_text(t) for t in prefs.get("job_types", []) if str(t).strip()]
    expected_salary = int(prefs.get("min_salary_npr", 0) or 0)
    prefers_remote = bool(prefs.get("remote_preferred", False))

    job_type = normalize_text(job.get("type", ""))
    job_salary_min = int(job.get("salary_min_npr", 0) or 0)
    job_remote = bool(job.get("remote_ok", False)) or job_type == "remote" or normalize_text(job.get("location")) == "remote"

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

    if expected_salary > 0 and job_salary_min > 0:
        if job_salary_min >= expected_salary:
            checks.append(("salary", 1.0))
            reasons.append("salary meets expectation")
        elif job_salary_min >= expected_salary * 0.8:
            checks.append(("salary", 0.6))
            reasons.append("salary slightly below expectation")
        else:
            checks.append(("salary", 0.15))
            reasons.append("salary below expectation")
    else:
        checks.append(("salary", 0.8))

    if prefers_remote:
        if job_remote:
            checks.append(("remote", 1.0))
            reasons.append("supports remote")
        else:
            checks.append(("remote", 0.35))
            reasons.append("on-site role")

    avg = sum(val for _, val in checks) / len(checks)
    earned = int(round(weight * avg))
    summary = ", ".join(reasons) if reasons else "No conflicting preferences."
    return earned, f"Preferences alignment ({earned}/{weight} pts): {summary}."


def score_skills_rules(
    candidate_skills: List[Dict[str, Any]],
    job_skills: List[Dict[str, Any]],
    weight: int,
) -> Tuple[int, List[Dict[str, Any]], List[Dict[str, Any]], str]:
    """Level 1 exact case-insensitive skill matching."""
    if not job_skills:
        return weight, [], [], "Job specifies no required skills; full base skill score awarded."

    cand_map = {
        normalize_text(s.get("name")): s
        for s in candidate_skills
        if normalize_text(s.get("name"))
    }

    matched: List[Dict[str, Any]] = []
    missing: List[Dict[str, Any]] = []
    total_importance = 0.0
    earned_importance = 0.0

    for js in job_skills:
        name = str(js.get("name", "")).strip()
        norm = normalize_text(name)
        if not norm:
            continue
        is_req = bool(js.get("required", 1))
        importance = 1.0 if is_req else 0.5
        total_importance += importance
        if norm in cand_map:
            earned_importance += importance
            matched.append(
                {
                    "skill": name,
                    "candidate_skill": cand_map[norm].get("name", name),
                    "match_type": "exact",
                    "credit": 1.0,
                    "required": is_req,
                }
            )
        else:
            missing.append({"skill": name, "required": is_req})

    if total_importance == 0:
        return weight, [], [], "No valid job skills configured."

    score = int(round(weight * (earned_importance / total_importance)))
    reason = (
        f"Exact skill match: {len(matched)}/{len(matched) + len(missing)} job skills matched "
        f"({score}/{weight} pts)."
    )
    return score, matched, missing, reason
