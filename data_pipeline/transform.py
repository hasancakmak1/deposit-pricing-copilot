"""Turn raw observations into one weekly table for modelling."""

from pathlib import Path

import pandas as pd

from data_pipeline.series import DAILY_SERIES

POLICY_RATE_PATH = Path("data") / "policy_rate_decisions.csv"
WEEK_RULE = "W-FRI"  # Weeks end on Friday, like the EVDS deposit rate series.


def load_policy_rates(path: Path = POLICY_RATE_PATH) -> pd.DataFrame:
    """Read the hand-maintained list of policy rate decisions."""
    df = pd.read_csv(path, parse_dates=["effective_date"])
    return df.sort_values("effective_date").reset_index(drop=True)


def to_weekly(raw: pd.DataFrame) -> pd.DataFrame:
    """Turn long raw data (series_name, date, value) into a wide weekly table.

    Daily series are averaged over the week. Weekly series keep their own value.
    """
    raw = raw.copy()
    raw["date"] = pd.to_datetime(raw["date"])
    wide = raw.pivot(index="date", columns="series_name", values="value").sort_index()

    columns = {}
    for name in wide.columns:
        weeks = wide[name].resample(WEEK_RULE)
        columns[name] = weeks.mean() if name in DAILY_SERIES else weeks.last()

    weekly = pd.DataFrame(columns)
    weekly.index.name = "week_end"
    return weekly


def add_policy_rate(weekly: pd.DataFrame, policy_rates: pd.DataFrame) -> pd.DataFrame:
    """Add the policy rate that was in force at the end of each week."""
    left = weekly.rename_axis("week_end").reset_index()
    left["week_end"] = left["week_end"].astype("datetime64[ns]")

    right = policy_rates.copy()
    right["effective_date"] = right["effective_date"].astype("datetime64[ns]")

    merged = pd.merge_asof(
        left, right, left_on="week_end", right_on="effective_date", direction="backward"
    )
    return merged.drop(columns="effective_date").set_index("week_end")


def build_weekly_table(raw: pd.DataFrame, policy_rates: pd.DataFrame) -> pd.DataFrame:
    """Build the weekly modelling table from raw observations and policy decisions."""
    return add_policy_rate(to_weekly(raw), policy_rates)