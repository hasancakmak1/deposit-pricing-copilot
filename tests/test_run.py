"""Tests for data_pipeline.run (no network calls)."""

from datetime import date

from data_pipeline import run

TODAY = date(2026, 12, 13)


def test_full_refresh_downloads_whole_history():
    assert run.choose_start_date(date(2026, 12, 4), TODAY, full=True) == run.HISTORY_START


def test_new_series_downloads_whole_history():
    assert run.choose_start_date(None, TODAY, full=False) == run.HISTORY_START


def test_update_goes_back_refresh_days_from_last_stored_date():
    assert run.choose_start_date(date(2026, 12, 4), TODAY, full=False) == date(2026, 9, 5)


def test_update_never_starts_before_history_start():
    assert run.choose_start_date(date(2002, 2, 1), TODAY, full=False) == run.HISTORY_START