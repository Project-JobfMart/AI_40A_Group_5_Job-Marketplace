"""Unit tests validating demo seed data integrity and formatting."""

import re

import pytest

from scripts import seed_db


class TestSeedDataIntegrity:
    def test_demo_users_cover_all_roles(self):
        roles = {role for _name, _email, role, _verified in seed_db.DEMO_USERS}
        assert roles == {"admin", "employer", "seeker"}

    def test_demo_companies_include_verified_and_unverified(self):
        owner_emails = {email for _name, email, role, _v in seed_db.DEMO_USERS if role == "employer"}
        states = set()
        for company in seed_db.DEMO_COMPANIES:
            assert company["owner_email"] in owner_emails
            assert company["name"].strip()
            states.add(company["verified"])
        assert states == {0, 1}

    def test_demo_jobs_do_not_disclose_salary_amounts(self):
        for job in seed_db.DEMO_JOBS:
            assert job["salary_min_npr"] == 0, job["title"]
            assert "NPR" not in job["salary"].upper(), job["title"]
            assert not re.search(r"\d", job["salary"]), job["title"]

    @pytest.mark.parametrize("job", seed_db.DEMO_JOBS, ids=lambda j: j["title"])
    def test_each_demo_job_has_valid_references_and_structure(self, job):
        company_names = {c["name"] for c in seed_db.DEMO_COMPANIES}
        skill_names = {name for name, _cat, _code in seed_db.SKILLS}
        assert job["company_name"] in company_names
        assert job["days_until_deadline"] > 0
        assert "What We Offer" in job["description"]
        assert set(job["required_skills"]).issubset(skill_names)
        assert set(job["nice_skills"]).issubset(skill_names)

    def test_taxonomy_relations_reference_known_skills_and_valid_weights(self):
        skill_names = {name for name, _cat, _code in seed_db.SKILLS}
        for src, tgt, rel, weight, std in seed_db.TAXONOMY_RELATIONS:
            assert src in skill_names
            assert tgt in skill_names
            assert rel.strip()
            assert 0.0 <= weight <= 1.0
            assert std.strip()

    def test_demo_candidates_reference_known_users_and_skills(self):
        seeker_emails = {email for _name, email, role, _v in seed_db.DEMO_USERS if role == "seeker"}
        skill_names = {name for name, _cat, _code in seed_db.SKILLS}
        valid_levels = {"Beginner", "Intermediate", "Advanced"}
        for cand in seed_db.DEMO_CANDIDATES:
            assert cand["email"] in seeker_emails
            assert cand["experience_years"] >= 0
            for skill_name, level in cand["skills"]:
                assert skill_name in skill_names
                assert level in valid_levels
