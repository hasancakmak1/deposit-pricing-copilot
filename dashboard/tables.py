"""Turn API answers into tables and chart data. No Streamlit here, so these functions are easy to test."""

import pandas as pd

BUCKET_NAMES = {"1m": "1 month", "3m": "3 months", "6m": "6 months", "1y": "1 year"}
SERIES_NAMES = {
    "deposit_rate_1m": "1-month deposit",
    "deposit_rate_3m": "3-month deposit",
    "deposit_rate_6m": "6-month deposit",
    "deposit_rate_1y": "1-year deposit",
    "funding_cost": "CBRT funding cost",
    "policy_rate": "Policy rate",
    "tlref": "TLREF",
}


def bucket_table(package: dict) -> pd.DataFrame:
    """One row per deposit term, ready to show."""
    market_rates = package["market"]["deposit_rates"]
    ranges = package["sensitivity"]["spread_range"]
    rows = []
    for row in package["recommendation"]["buckets"]:
        name = row["bucket"]
        rows.append({
            "Term": BUCKET_NAMES.get(name, name),
            "Market rate (%)": row["market_rate"],
            "Market rate source": market_rates[name]["source"],
            "Recommended rate (%)": row["rate"],
            "Spread (points)": row["spread"],
            "Spread range (points)": f"{ranges[name]['min']:+.2f} to {ranges[name]['max']:+.2f}",
            "New deposits (TRY bn)": row["volume_bn"],
        })
    return pd.DataFrame(rows).round(2)


def market_frame(market: dict) -> pd.DataFrame:
    """Weekly rates with readable names, indexed by date. Missing values stay empty (gaps in the chart)."""
    frame = pd.DataFrame(market["data"])
    frame["week_end"] = pd.to_datetime(frame["week_end"])
    return frame.set_index("week_end")[list(SERIES_NAMES)].rename(columns=SERIES_NAMES)