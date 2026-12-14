import json
import numbers

import altair as alt
import pandas as pd
import streamlit as st

from agent import data_facts, is_safe
from llm import ask


def run_query(con, sql):
    if not is_safe(sql):
        raise ValueError("Only a single SELECT query is allowed")
    return con.execute(sql).df()


def build_prompt(facts, request, current, error):
    return f"""Plan a dashboard for a DuckDB table called data.
{facts}
Current dashboard (change it if the user asks, else make a new one): {current}
Request: {request}
Last error to fix: {error}
Reply with JSON only, in this shape:
{{"title": "...",
 "kpis": [{{"title": "...", "sql": "..."}}],
 "charts": [{{"title": "...", "type": "bar", "sql": "..."}}]}}
Rules: 2 to 4 kpis, each SQL returns one value. 2 to 4 charts, type is bar, line
or pie, each SQL returns exactly two columns: label then number.
Use only SELECT queries on data. Never total or average ID columns."""


def make_plan(con, request, current):
    error = "none"
    facts = data_facts(con)
    for _ in range(3):
        try:
            reply = ask(build_prompt(facts, request, current, error))
            plan = json.loads(reply[reply.index("{"):reply.rindex("}") + 1])
            for item in plan["kpis"] + plan["charts"]:
                run_query(con, item["sql"])  # every query must work
                item["title"]
            return plan, ""
        except Exception as e:
            error = str(e)
            if "RESOURCE_EXHAUSTED" in error:
                return None, "Gemini free limit reached. Try again later."
    return None, "Could not build the dashboard: " + error


def draw_kpi(box, title, value):
    if isinstance(value, numbers.Number) and not pd.isna(value):
        value = f"{value:,.0f}" if value == int(value) else f"{value:,.2f}"
    box.metric(title, str(value))


def draw_chart(box, chart, df):
    data = df.iloc[:, :2].set_axis(["label", "value"], axis=1)
    box.markdown(f"**{chart['title']}**")
    kind = "T" if pd.api.types.is_datetime64_any_dtype(data["label"]) else "N"
    base = alt.Chart(data)
    if chart.get("type") == "pie":
        picture = base.mark_arc().encode(
            theta="value:Q", color=alt.Color("label:N", title=None),
            tooltip=["label", "value"])
    else:
        mark = base.mark_line(point=True) if chart.get("type") == "line" else base.mark_bar()
        picture = mark.encode(
            x=alt.X(f"label:{kind}", sort=None, title=None),
            y=alt.Y("value:Q", title=None), tooltip=["label", "value"])
    box.altair_chart(picture)


def dashboard_panel():
    state = st.session_state
    if state.get("dash_file") != state.file_id:
        state.plan, state.dash_file = None, state.file_id

    st.subheader("Dashboard")
    with st.form("dashboard_form"):
        request = st.text_input("Describe the dashboard, or a change to it")
        submitted = st.form_submit_button("Generate dashboard")
    if submitted and request:
        with st.spinner("Designing..."):
            plan, error = make_plan(state.con, request, json.dumps(state.plan))
        if plan:
            state.plan = plan
        else:
            st.error(error)

    plan = state.plan
    if not plan:
        return
    st.markdown(f"### {plan.get('title', 'Dashboard')}")
    try:
        if plan["kpis"]:
            for box, kpi in zip(st.columns(len(plan["kpis"])), plan["kpis"]):
                draw_kpi(box, kpi["title"], run_query(state.con, kpi["sql"]).iloc[0, 0])
        boxes = st.columns(2)
        for number, chart in enumerate(plan["charts"]):
            draw_chart(boxes[number % 2], chart, run_query(state.con, chart["sql"]))
    except Exception as e:
        st.error(f"Could not draw the dashboard: {e}")