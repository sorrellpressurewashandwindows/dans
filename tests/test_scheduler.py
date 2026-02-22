from datetime import date, timedelta

from app import ALLOWED_FREQUENCIES_WEEKS, compute_next_clean, days_until


def test_compute_next_clean_adds_frequency_weeks():
    assert compute_next_clean("2026-01-01", 4) == "2026-01-29"
    assert compute_next_clean("2026-01-01", 6) == "2026-02-12"
    assert compute_next_clean("2026-01-01", 8) == "2026-02-26"


def test_allowed_frequencies_are_4_6_8_weeks():
    assert ALLOWED_FREQUENCIES_WEEKS == (4, 6, 8)


def test_days_until_for_future_and_past():
    tomorrow = (date.today() + timedelta(days=1)).strftime("%Y-%m-%d")
    yesterday = (date.today() - timedelta(days=1)).strftime("%Y-%m-%d")

    assert days_until(tomorrow) == 1
    assert days_until(yesterday) == -1
