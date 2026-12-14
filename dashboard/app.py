"""Dashboard for the deposit pricing copilot.

Start the API first, then in a second terminal:
    python -m streamlit run dashboard/app.py
"""

import pandas as pd
import streamlit as st

from dashboard import client
from dashboard.client import APIError

BUCKET_NAMES = {"1m": "1 month", "3m": "3 months", "6m": "6 months", "1y": "1 year"}

st.set_page_config(page_title="Deposit Pricing Copilot", layout="wide")
st.title("Deposit Pricing Copilot")
st.caption("Weekly deposit pricing advice for a synthetic bank. Public CBRT (EVDS) data and stated assumptions only.")


@st.cache_data(ttl=300, show_spinner="Calculating...")
def get_recommendation(growth: float, min_term_share: float, max_spread: float) -> dict:
    """Cached, so the same settings are not sent (and logged) again every time the page redraws."""
    return client.recommend({"growth": growth, "min_term_share": min_term_share, "max_spread": max_spread})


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


with st.sidebar:
    st.header("Settings")
    with st.form("settings"):
        growth = st.slider("Funding growth target (%)", -20, 50, 0, step=1)
        min_term_share = st.slider("Minimum share of term deposits (%)", 0, 60, 25, step=5)
        max_spread = st.slider("Largest distance from the market (points)", 0.5, 5.0, 3.0, step=0.5)
        st.form_submit_button("Calculate")
    st.caption("Every new set of settings is saved in the recommendation history.")

try:
    client.health()
    package = get_recommendation(growth / 100, min_term_share / 100, max_spread)
except APIError as error:
    st.error(f"{error}\n\nIs the API running? Start it in another terminal: `uvicorn api.main:app --reload`")
    st.stop()

recommendation = package["recommendation"]
st.subheader(f"Recommendation for the week ending {package['week_end']}")

for warning in package["warnings"]:
    st.warning(warning)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Average rate", f"{recommendation['average_rate']:.2f}%")
col2.metric("Funding need", f"TRY {recommendation['funding_need_bn']:.1f} bn")
col3.metric("Expected new deposits", f"TRY {recommendation['total_volume_bn']:.1f} bn")
col4.metric("Term deposit share", f"{recommendation['term_share'] * 100:.0f}%")

st.dataframe(bucket_table(package), hide_index=True)
st.caption(
    "Spread = recommended rate minus market rate. The spread range shows how the advice changes "
    "if customers react more or less strongly to our rates."
)