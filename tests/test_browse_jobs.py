"""Browse Jobs tests: unit (pure rules) + integration (real routes and database)."""
import config
from app.models.job import Job


def add_job(title="Python Developer", company="Acme", location="Kathmandu",
            category="IT", description="Build web apps.", job_type="full-time",
            salary=None, status="open"):
    job = Job()
    job.create(title, company, location, category, description, job_type, salary, status)
    job.close()


# ---------- unit: pure rules ----------
def test_clean_page_defaults_to_one():
    for bad in (None, "", "abc", "0", "-3", "1.5"):
        assert Job.clean_page(bad) == 1


def test_clean_page_accepts_numbers():
    assert Job.clean_page("4") == 4


def test_clean_job_type_only_allows_known_types():
    assert Job.clean_job_type("contract") == "contract"
    assert Job.clean_job_type("hacker") == ""
    assert Job.clean_job_type(None) == ""


def test_clean_text_trims_and_caps_length():
    assert Job.clean_text("  python  ") == "python"
    assert Job.clean_text(None) == ""
    assert len(Job.clean_text("x" * 500)) == 100


def test_escape_like_neutralises_wildcards():
    assert Job.escape_like("100%_off") == "100\\%\\_off"


# ---------- integration: the page ----------
def test_browse_is_public_and_lists_open_jobs(client):
    add_job("Python Developer")
    resp = client.get("/jobs")
    html = resp.get_data(as_text=True)
    assert resp.status_code == 200
    assert "Python Developer" in html and "1 job found" in html


def test_empty_state_message(client):
    html = client.get("/jobs").get_data(as_text=True)
    assert "No jobs found" in html


def test_closed_jobs_are_hidden(client):
    add_job("Hidden Job", status="closed")
    assert "Hidden Job" not in client.get("/jobs").get_data(as_text=True)


def test_newest_job_is_first(client):
    add_job("Older Job")
    add_job("Newer Job")
    html = client.get("/jobs").get_data(as_text=True)
    assert html.index("Newer Job") < html.index("Older Job")


def test_keyword_search_matches_title_company_and_description(client):
    add_job("Designer", company="Zeta Corp", description="Make logos")
    add_job("Writer", company="Blue Ink", description="Write about python snakes")
    assert "Designer" in client.get("/jobs?q=zeta").get_data(as_text=True)
    assert "Writer" in client.get("/jobs?q=snakes").get_data(as_text=True)
    html = client.get("/jobs?q=designer").get_data(as_text=True)
    assert "Designer" in html and "Writer" not in html


def test_location_filter(client):
    add_job("Job A", location="Pokhara")
    add_job("Job B", location="Kathmandu")
    html = client.get("/jobs?location=pokhara").get_data(as_text=True)
    assert "Job A" in html and "Job B" not in html


def test_job_type_filter(client):
    add_job("Intern Job", job_type="internship")
    add_job("Full Job", job_type="full-time")
    html = client.get("/jobs?job_type=internship").get_data(as_text=True)
    assert "Intern Job" in html and "Full Job" not in html


def test_unknown_job_type_is_ignored(client):
    add_job("Full Job")
    assert "Full Job" in client.get("/jobs?job_type=nonsense").get_data(as_text=True)


def test_category_filter_and_dropdown_lists_categories(client):
    add_job("Tech Job", category="IT")
    add_job("Money Job", category="Finance")
    html = client.get("/jobs?category=Finance").get_data(as_text=True)
    assert "Money Job" in html and "Tech Job" not in html
    assert '<option value="IT"' in html  # dropdown still shows every category


def test_filters_work_together(client):
    add_job("Match", location="Pokhara", job_type="part-time", category="IT")
    add_job("Wrong place", location="Kathmandu", job_type="part-time", category="IT")
    html = client.get("/jobs?location=pokhara&job_type=part-time&category=IT").get_data(as_text=True)
    assert "Match" in html and "Wrong place" not in html


def test_percent_sign_is_not_a_wildcard(client):
    add_job("Normal Job")
    assert "Normal Job" not in client.get("/jobs?q=%25").get_data(as_text=True)


def test_sql_injection_text_is_just_text(client):
    add_job("Safe Job")
    resp = client.get("/jobs?q=' OR '1'='1")
    assert resp.status_code == 200
    assert "Safe Job" not in resp.get_data(as_text=True)


def test_html_in_job_data_is_escaped(client):
    add_job("<script>alert(1)</script>")
    html = client.get("/jobs").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


def test_search_box_keeps_the_typed_value(client):
    html = client.get("/jobs?q=python&location=Pokhara").get_data(as_text=True)
    assert 'value="python"' in html and 'value="Pokhara"' in html


# ---------- integration: paging ----------
def test_paging_splits_results_and_keeps_filters(client):
    per_page = config.JOBS_PER_PAGE
    for i in range(per_page + 2):
        add_job(f"Dev {i:02d}", category="IT")
    page1 = client.get("/jobs?category=IT").get_data(as_text=True)
    page2 = client.get("/jobs?category=IT&page=2").get_data(as_text=True)
    assert "Page 1 of 2" in page1 and "Page 2 of 2" in page2
    assert page1.count("job-card") == per_page
    assert page2.count("job-card") == 2
    next_link = page1[page1.index("Next") - 80:page1.index("Next")]
    assert "page=2" in next_link and "category=IT" in next_link  # filter kept in link


def test_page_too_high_shows_last_page_and_bad_page_shows_first(client):
    for i in range(config.JOBS_PER_PAGE + 1):
        add_job(f"Dev {i}")
    assert "Page 2 of 2" in client.get("/jobs?page=999").get_data(as_text=True)
    assert "Page 1 of 2" in client.get("/jobs?page=abc").get_data(as_text=True)


def test_no_paging_links_when_one_page(client):
    add_job()
    assert "pagination" not in client.get("/jobs").get_data(as_text=True)


# ---------- integration: detail page ----------
def test_detail_page_shows_the_job(client):
    add_job("Detail Job", salary="NPR 50,000", description="Full description here")
    from app.helpers import query  # type: ignore[import-not-found]
    job_id = query("SELECT id FROM jobs")[0]["id"]
    resp = client.get(f"/jobs/{job_id}")
    html = resp.get_data(as_text=True)
    assert resp.status_code == 200
    assert "Detail Job" in html and "Full description here" in html and "NPR 50,000" in html


def test_detail_of_missing_or_closed_job_is_404(client):
    add_job("Closed", status="closed")
    from app.helpers import query  # type: ignore[import-not-found]
    closed_id = query("SELECT id FROM jobs")[0]["id"]
    assert client.get(f"/jobs/{closed_id}").status_code == 404
    assert client.get("/jobs/99999").status_code == 404
    assert client.get("/jobs/abc").status_code == 404


def test_navbar_links_to_browse_jobs(client):
    assert 'href="/jobs"' in client.get("/login").get_data(as_text=True)
