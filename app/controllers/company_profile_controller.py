from urllib.parse import urlparse

from app.models import company_profile as store

SIZES = ["1-10", "11-50", "51-200", "201-500", "501-1000", "1000+"]

LIMITS = {"name": 100, "industry": 100, "location": 150,
          "website": 255, "description": 2000}


def get_profile(user_id):
    return store.get_by_user(user_id)


def get_company_for_employer(employer_id):
    """Use this on job posting pages to show the employer's company details."""
    return store.get_by_user(employer_id)


def save_profile(user_id, clean):
    store.save(user_id, clean)
    return clean


def initials(name):
    words = (name or "").split()[:2]
    return "".join(word[0] for word in words).upper() or "?"


def _clean_website(value):
    """Return (website, error). An empty website is allowed."""
    if not value:
        return "", None
    if not value.lower().startswith(("http://", "https://")):
        value = "https://" + value
    parsed = urlparse(value)
    host = parsed.hostname or ""
    if " " in value or "." not in host or len(value) > LIMITS["website"]:
        return value, "Enter a valid website, such as https://example.com."
    return value, None


def validate(data):
    """Return (clean_data, errors). errors is empty when everything is valid."""
    def text(key):
        value = data.get(key, "")
        return value.strip() if isinstance(value, str) else ""

    clean = {key: text(key) for key in
             ("name", "industry", "size", "location", "website", "description")}
    errors = {}

    labels = {"name": "Company name", "industry": "Industry",
              "location": "Location", "description": "Company description"}
    for key, label in labels.items():
        if not clean[key]:
            errors[key] = f"{label} is required."
        elif len(clean[key]) > LIMITS[key]:
            errors[key] = f"{label} must be at most {LIMITS[key]} characters."

    if clean["size"] not in SIZES:
        errors["size"] = "Choose a company size."

    clean["website"], website_error = _clean_website(clean["website"])
    if website_error:
        errors["website"] = website_error

    return clean, errors
