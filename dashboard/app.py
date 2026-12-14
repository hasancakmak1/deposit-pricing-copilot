"""Dashboard for the deposit pricing copilot.

Start the API first, then in a second terminal:
    python -m streamlit run dashboard/app.py
"""

import altair as alt
import streamlit as st

from dashboard import client
from dashboard.client import APIError
from dashboard.tables import (
    SERIES_NAMES,
    bucket_table,
    history_table,
    market_frame,
    scenario_path,
    scenario_table,
)

PERIODS = {"1 year": 52, "2 years": 104, "5 years": 260, "10 years": 520}

st.set_page_config(page_title="Deposit Pricing Copilot", layout="wide")
st.title("Deposit Pricing Copilot")
st.caption("Weekly deposit pricing advice for a synthetic bank. Public CBRT (EVDS) data and stated assumptions only.")


@st.cache_data(ttl=300, show_spinner="Calculating...")
def get_recommendation(growth: float, min_term_share: float, max_spread: float) -> dict:
    """Cached, so the same settings are not sent (and logged) again every time the page redraws."""
    return client.recommend({"growth": growth, "min_term_share": min_term_share, "max_spread": max_spread})


@st.cache_data(ttl=300, show_spinner="Loading market data...")
def get_market(weeks: int) -> dict:
    return client.market(weeks)


@st.cache_data(ttl=300, show_spinner="Running the scenario...")
def get_scenario(shock: float, weeks: int, growth: float, min_term_share: float, max_spread: float) -> dict:
    settings = {"growth": growth, "min_term_share": min_term_share, "max_spread": max_spread}
    return client.scenario({"shock": shock, "weeks": weeks, **settings})


@st.cache_data(ttl=300, show_spinner="Writing the explanation (the language model can take a few seconds)...")
def get_explanation(growth: float, min_term_share: float, max_spread: float, use_llm: bool) -> dict:
    settings = {"growth": growth, "min_term_share": min_term_share, "max_spread": max_spread}
    return client.explain({**settings, "use_llm": use_llm})


def zoomed_line_chart(frame, x_title: str):
    """Line chart whose y-axis covers only the data, so small changes are visible."""
    x_field = frame.index.name
    data = frame.reset_index().melt(id_vars=x_field, var_name="Series", value_name="Rate")
    chart = (
        alt.Chart(data)
        .mark_line(point=True)
        .encode(
            x=alt.X(field=x_field, type="quantitative", title=x_title,
                    scale=alt.Scale(domain=[0, int(frame.index.max())], nice=False), axis=alt.Axis(tickMinStep=1)),
            y=alt.Y(field="Rate", type="quantitative", title="% per year", scale=alt.Scale(zero=False)),
            color=alt.Color(field="Series", type="nominal", title=None),
            tooltip=[alt.Tooltip(field=x_field, title="Week"), "Series:N", alt.Tooltip(field="Rate", format=".2f")],
        )
    )
    st.altair_chart(chart)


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

week_tab, market_tab, scenario_tab, explain_tab, history_tab = st.tabs(
    ["This week", "Market", "Scenario", "Explanation", "History"]
)

with week_tab:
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

with market_tab:
    st.subheader("Market rates")
    left, right = st.columns([1, 2])
    period = left.radio("Period", list(PERIODS), index=1, horizontal=True)
    chosen = right.multiselect(
        "Series", list(SERIES_NAMES.values()), default=["3-month deposit", "CBRT funding cost", "Policy rate"]
    )
    try:
        frame = market_frame(get_market(PERIODS[period]))
    except APIError as error:
        st.error(str(error))
        st.stop()

    if chosen:
        st.line_chart(frame[chosen], y_label="% per year")
    else:
        st.info("Choose at least one series.")
    st.caption(
        "Weekly averages from CBRT EVDS. Deposit rates for the latest week appear after EVDS publishes them, "
        "so the deposit lines can end one week before the others."
    )

with scenario_tab:
    st.subheader("What if the CBRT funding cost changes?")
    st.caption("The change is permanent and everything else stays the same. Pricing settings come from the sidebar.")
    with st.form("scenario"):
        left, right = st.columns(2)
        shock = left.slider("Change in the funding cost (points)", -10.0, 10.0, -1.0, step=0.25)
        weeks = right.slider("Weeks to show", 1, 12, 8)
        st.form_submit_button("Run scenario")
    try:
        result = get_scenario(shock, weeks, growth / 100, min_term_share / 100, max_spread)
    except APIError as error:
        st.error(str(error))
        st.stop()

    for warning in result["warnings"]:
        st.warning(warning)

    today, after = result["today"]["average_rate"], result["after"]["average_rate"]
    col1, col2 = st.columns(2)
    col1.metric("Average recommended rate today", f"{today:.2f}%")
    col2.metric(
        f"After {result['weeks']} weeks", f"{after:.2f}%", delta=f"{after - today:+.2f} points", delta_color="off"
    )

    st.markdown("**Expected market rates, week by week**")
    zoomed_line_chart(scenario_path(result), x_title="Weeks after the change")
    st.dataframe(scenario_table(result), hide_index=True)
    st.caption(
        "Market paths come from the pass-through model (notebook 04). "
        "The model looks back 4 weeks, so after week 4 it expects no further change."
    )

with explain_tab:
    st.subheader("This week's advice in plain English")
    st.caption(
        "The language model runs on this computer (Ollama). Its text is shown only if every number, "
        "direction and warning passes the validator. Otherwise the template text is shown."
    )
    if client.IN_PROCESS:
        st.info("This online demo has no language model, so the template text is shown. Run the project on your own computer with Ollama to see the AI text.")
    with st.form("explain"):
        use_llm = st.checkbox("Use the local language model", value=not client.IN_PROCESS)
        if st.form_submit_button("Write explanation"):
            st.session_state["explain_request"] = (growth / 100, min_term_share / 100, max_spread, use_llm)

    if "explain_request" in st.session_state:
        try:
            explanation = get_explanation(*st.session_state["explain_request"])
        except APIError as error:
            st.error(str(error))
            st.stop()

        if explanation["source"] == "llm":
            st.success(f"Written by the language model ({explanation['model']}) and checked by the validator.")
        else:
            st.info(explanation["note"])
        for warning in explanation["warnings"]:
            st.warning(warning)

        st.markdown(explanation["text"])

        if explanation["problems"]:
            with st.expander("Why the language model's text was not used"):
                for problem in explanation["problems"]:
                    st.markdown(f"- {problem}")
                st.markdown("**Rejected text:**")
                st.text(explanation["rejected_text"])

with history_tab:
    st.subheader("Saved recommendations")
    st.caption("Every recommendation calculated with new settings is saved by the API. Newest first.")
    try:
        entries = client.history(limit=20)
    except APIError as error:
        st.error(str(error))
        st.stop()

    if entries:
        st.dataframe(history_table(entries), hide_index=True)
    else:
        st.info("No recommendations saved yet.")