"""Tests for data_pipeline.fetch. These tests do not call the real EVDS API."""

from datetime import datetime, timedelta

import pandas as pd
import pytest

from data_pipeline import fetch

FMT = fetch.DATE_FORMAT


def test_split_single_year():
    assert fetch.split_date_range("01-03-2026", "13-12-2026") == [
        ("01-03-2026", "13-12-2026"),
    ]


def test_split_multiple_years():
    assert fetch.split_date_range("15-06-2024", "10-02-2026") == [
        ("15-06-2024", "31-12-2024"),
        ("01-01-2025", "31-12-2025"),
        ("01-01-2026", "10-02-2026"),
    ]


def test_chunks_are_contiguous_and_below_limit():
    chunks = fetch.split_date_range("01-01-2002", "13-12-2026")

    previous_end = None
    for start, end in chunks:
        start_day = datetime.strptime(start, FMT)
        end_day = datetime.strptime(end, FMT)
        # A chunk never covers more than one year, so it stays far below 1000 observations.
        assert (end_day - start_day).days + 1 <= 366
        # Each chunk starts the day after the previous one ends: no gaps, no overlaps.
        if previous_end is not None:
            assert start_day == previous_end + timedelta(days=1)
        previous_end = end_day

    assert chunks[0][0] == "01-01-2002"
    assert chunks[-1][1] == "13-12-2026"


def test_split_rejects_reversed_dates():
    with pytest.raises(ValueError):
        fetch.split_date_range("13-12-2026", "01-01-2026")


def test_api_key_is_not_in_url():
    url = fetch.build_url("TP.TRY.MT02", "01-01-2026", "13-12-2026")
    assert "series=TP.TRY.MT02" in url
    assert "key=" not in url


def test_fetch_series_combines_chunks(monkeypatch):
    def fake_fetch_chunk(code, start_date, end_date, name):
        year = int(start_date[-4:])
        return pd.DataFrame({
            "date": pd.to_datetime([f"31-12-{year}", f"30-06-{year}"], format=FMT),
            name: [float(year), float(year) + 0.5],
        })

    monkeypatch.setattr(fetch, "_fetch_chunk", fake_fetch_chunk)
    monkeypatch.setattr(fetch.time, "sleep", lambda seconds: None)

    df = fetch.fetch_series("TP.TEST", "01-01-2024", "31-12-2025", "value")

    assert len(df) == 4
    assert df["date"].is_monotonic_increasing
    assert list(df.columns) == ["date", "value"]


def test_fetch_series_returns_empty_table_when_no_data(monkeypatch):
    def fake_empty_chunk(code, start_date, end_date, name):
        return pd.DataFrame(columns=["date", name])

    monkeypatch.setattr(fetch, "_fetch_chunk", fake_empty_chunk)
    monkeypatch.setattr(fetch.time, "sleep", lambda seconds: None)

    df = fetch.fetch_series("TP.TEST", "01-01-2024", "31-12-2025", "value")

    assert df.empty
    assert list(df.columns) == ["date", "value"]