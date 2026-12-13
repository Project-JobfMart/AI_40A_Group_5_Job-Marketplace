"""F20 - Multi-Criteria Filtering: data model and filtering logic.

Pure Python (no Flask imports) so it can be unit-tested and reused by the
keyword-search and pagination features.
"""
from dataclasses import dataclass
from typing import Iterable, List, Optional


@dataclass(frozen=True)
class Job:
    id: int
    title: str
    company: str
    location: str
    job_type: str          # e.g. Full-time, Part-time, Internship, Contract
    experience_level: str  # e.g. Entry, Mid, Senior
    salary: str
    description: str


# Sample records. Replace with your database query when the data layer is ready.
JOBS: List[Job] = [
    Job(1, "Junior Python Developer", "Himalayan Tech", "Kathmandu", "Full-time", "Entry",
        "NPR 40,000 - 55,000", "Build and maintain Flask services for fintech clients."),
    Job(2, "Senior Backend Engineer", "Everest Soft", "Lalitpur", "Full-time", "Senior",
        "NPR 150,000 - 200,000", "Lead API design and mentor a team of four developers."),
    Job(3, "UI/UX Design Intern", "Pixel Pokhara", "Pokhara", "Internship", "Entry",
        "NPR 15,000 stipend", "Assist the design team with prototypes and user research."),
    Job(4, "Data Analyst", "Annapurna Analytics", "Kathmandu", "Full-time", "Mid",
        "NPR 70,000 - 95,000", "Turn survey and sales data into weekly dashboards."),
    Job(5, "QA Engineer", "Terai Systems", "Biratnagar", "Contract", "Mid",
        "NPR 60,000 - 80,000", "Write automated test suites for a logistics platform."),
    Job(6, "Part-time Content Writer", "Lumbini Media", "Bhaktapur", "Part-time", "Entry",
        "NPR 25,000 - 30,000", "Create tech and career articles for a Nepali audience."),
    Job(7, "DevOps Engineer", "Everest Soft", "Kathmandu", "Full-time", "Senior",
        "NPR 130,000 - 170,000", "Own CI/CD pipelines and cloud infrastructure."),
    Job(8, "Customer Support Associate", "Himalayan Tech", "Pokhara", "Part-time", "Entry",
        "NPR 22,000 - 28,000", "Handle chat and email support for SaaS customers."),
]

_ALL_VALUES = {"", "all"}


def _is_active(value: Optional[str]) -> bool:
    """A criterion is applied only if it is non-empty and not 'all'."""
    return value is not None and value.strip().lower() not in _ALL_VALUES


def _norm(value: Optional[str]) -> str:
    return (value or "").strip().lower()


def get_filter_options(jobs: Iterable[Job] = JOBS) -> dict:
    """Return sorted unique values for each filter dropdown."""
    jobs = list(jobs)
    return {
        "locations": sorted({j.location for j in jobs}),
        "job_types": sorted({j.job_type for j in jobs}),
        "experience_levels": sorted({j.experience_level for j in jobs}),
    }


def filter_jobs(
    jobs: Iterable[Job] = JOBS,
    location: Optional[str] = None,
    job_type: Optional[str] = None,
    experience_level: Optional[str] = None,
    keyword: Optional[str] = None,
) -> List[Job]:
    """Return jobs matching ALL active criteria (AND logic, case-insensitive).

    Empty values and "all" are ignored. `keyword` is optional so this function
    composes with the keyword-search feature.
    """
    result = list(jobs)

    if _is_active(location):
        result = [j for j in result if _norm(j.location) == _norm(location)]
    if _is_active(job_type):
        result = [j for j in result if _norm(j.job_type) == _norm(job_type)]
    if _is_active(experience_level):
        result = [j for j in result if _norm(j.experience_level) == _norm(experience_level)]
    if _is_active(keyword):
        kw = _norm(keyword)
        result = [
            j for j in result
            if kw in _norm(j.title) or kw in _norm(j.company) or kw in _norm(j.description)
        ]
    return result
