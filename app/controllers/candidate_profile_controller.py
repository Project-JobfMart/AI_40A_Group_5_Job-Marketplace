from app.models import candidate_profile as store


FIELD_LIMITS = {
    "headline": 200,
    "education": 2000,
    "experience": 2000,
    "location": 150,
    "preferences": 500,
}


def validate(data):
    if not isinstance(data, dict):
        return {}, {"form": "Invalid profile data."}

    cleaned = {}
    errors = {}
    for field, limit in FIELD_LIMITS.items():
        value = data.get(field, "")
        value = value.strip() if isinstance(value, str) else ""
        if not value:
            errors[field] = f"{field.title()} is required."
        elif len(value) > limit:
            errors[field] = f"{field.title()} must be at most {limit} characters."
        cleaned[field] = value

    return cleaned, errors


def calculate_completeness(profile):
    profile = profile if isinstance(profile, dict) else {}
    completed = sum(
        bool(
            profile.get(field, "").strip()
            if isinstance(profile.get(field), str)
            else profile.get(field)
        )
        for field in FIELD_LIMITS
    )
    return round(completed / len(FIELD_LIMITS) * 100)


def get_candidate_for_user(user_id):
    return store.get_by_user(user_id)


def save_candidate_for_user(user_id, data):
    cleaned, errors = validate(data)
    if errors:
        return None, errors

    store.save(user_id, cleaned)
    return cleaned, {}
