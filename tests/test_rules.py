"""TDD: pure business rules for job applications."""
from app.application_rules import (STATUSES, STATUS_LABELS, confirmation_message, parse_page, status_filter,
                                   total_pages, validate_cover_note)


def test_empty_or_missing_note_is_allowed():
    assert validate_cover_note(None) == (None, None)
    assert validate_cover_note("   ") == (None, None)


def test_note_is_trimmed():
    assert validate_cover_note("  Hire me  ") == ("Hire me", None)


def test_note_limit_is_1000_characters():
    assert validate_cover_note("a" * 1000)[1] is None
    note, error = validate_cover_note("a" * 1001)
    assert note is None and "1000" in error


def test_note_must_be_text():
    assert validate_cover_note(123)[1] == "Cover note must be text."


def test_status_filter_accepts_only_known_statuses():
    assert status_filter("shortlisted") == "shortlisted"
    assert status_filter("DROP TABLE") == "" and status_filter(None) == ""


def test_every_status_has_a_label():
    assert set(STATUSES) == set(STATUS_LABELS)
    assert STATUSES[0] == "submitted"


def test_confirmation_message():
    assert confirmation_message("Dev", "Acme") == "Application submitted for Dev at Acme."


def test_paging_helpers():
    assert parse_page("3") == 3 and parse_page("0") == 1 and parse_page("x") == 1 and parse_page(None) == 1
    assert total_pages(0, 10) == 1 and total_pages(10, 10) == 1 and total_pages(11, 10) == 2
