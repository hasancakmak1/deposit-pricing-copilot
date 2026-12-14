"""Tests for api.history. Each test uses a temporary database file."""

from api import history


def make_package(generated_at, growth=0.0, rate_3m=44.0):
    return {
        "week_end": "2026-12-11",
        "generated_at": generated_at,
        "settings": {"growth": growth, "min_term_share": 0.25, "max_spread": 3.0, "steepness": 0.8},
        "recommendation": {
            "buckets": [
                {"bucket": "1m", "market_rate": 43.0, "rate": 42.5, "spread": -0.5, "volume_bn": 30.0},
                {"bucket": "3m", "market_rate": 43.5, "rate": rate_3m, "spread": 0.5, "volume_bn": 8.0},
            ],
            "average_rate": 42.8,
            "feasible": True,
        },
    }


def test_empty_history_returns_empty_list(tmp_path):
    assert history.load(db_path=tmp_path / "test.duckdb") == []


def test_saved_package_comes_back_unchanged(tmp_path):
    db = tmp_path / "test.duckdb"
    package = make_package("2026-12-14T10:00:00+00:00")

    history.save(package, db_path=db)

    assert history.load(db_path=db) == [package]


def test_newest_package_comes_first(tmp_path):
    db = tmp_path / "test.duckdb"
    history.save(make_package("2026-12-14T10:00:00+00:00", growth=0.0), db_path=db)
    history.save(make_package("2026-12-14T12:00:00+00:00", growth=0.1), db_path=db)

    loaded = history.load(db_path=db)

    assert [p["settings"]["growth"] for p in loaded] == [0.1, 0.0]


def test_limit_returns_only_the_latest(tmp_path):
    db = tmp_path / "test.duckdb"
    for hour in range(10, 15):
        history.save(make_package(f"2026-12-14T{hour}:00:00+00:00"), db_path=db)

    loaded = history.load(limit=2, db_path=db)

    assert [p["generated_at"] for p in loaded] == ["2026-12-14T14:00:00+00:00", "2026-12-14T13:00:00+00:00"]


def test_summary_has_one_rate_per_bucket():
    summary = history.summarize(make_package("2026-12-14T10:00:00+00:00", rate_3m=44.78))

    assert summary["rates"] == {"1m": 42.5, "3m": 44.78}
    assert summary["average_rate"] == 42.8
    assert summary["feasible"] is True


def test_same_second_keeps_save_order(tmp_path):
    db = tmp_path / "test.duckdb"
    history.save(make_package("2026-12-14T10:00:00+00:00", growth=0.0), db_path=db)
    history.save(make_package("2026-12-14T10:00:00+00:00", growth=0.1), db_path=db)

    loaded = history.load(db_path=db)

    assert [p["settings"]["growth"] for p in loaded] == [0.1, 0.0]