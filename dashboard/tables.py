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



def scenario_path(result: dict) -> pd.DataFrame:
    """Expected market rate per term for each week after the change, for a line chart."""
    rows = {step["week"]: step["rates"] for step in result["market_path"]}
    frame = pd.DataFrame.from_dict(rows, orient="index").rename(columns=BUCKET_NAMES)
    frame.index.name = "Weeks after the change"
    return frame


def scenario_table(result: dict) -> pd.DataFrame:
    """Market and recommended rates today and after the change, one row per term."""
    today, after = result["today"], result["after"]
    rows = []
    for name in today["recommended_rates"]:
        rows.append({
            "Term": BUCKET_NAMES.get(name, name),
            "Market today (%)": today["market_rates"][name],
            "Market after (%)": after["market_rates"][name],
            "Recommended today (%)": today["recommended_rates"][name],
            "Recommended after (%)": after["recommended_rates"][name],
            "Change (points)": after["recommended_rates"][name] - today["recommended_rates"][name],
        })
    return pd.DataFrame(rows).round(2)



def history_table(entries: list[dict]) -> pd.DataFrame:
    """One row per saved recommendation, newest first, with its settings and rates."""
    rows = []
    for entry in entries:
        settings = entry["settings"]
        row = {
            "Saved at (UTC)": entry["generated_at"][:16].replace("T", " "),
            "Week": entry["week_end"],
            "Growth target (%)": settings["growth"] * 100,
            "Min. term share (%)": settings["min_term_share"] * 100,
            "Max. spread (points)": settings["max_spread"],
            "Feasible": entry["feasible"],
            "Average rate (%)": entry["average_rate"],
        }
        row.update({f"{BUCKET_NAMES.get(name, name)} (%)": rate for name, rate in entry["rates"].items()})
        rows.append(row)
    return pd.DataFrame(rows).round(2)