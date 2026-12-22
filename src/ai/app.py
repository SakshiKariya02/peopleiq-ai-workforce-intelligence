"""PeopleIQ: local workforce reporting, AI Copilot and knowledge assistant."""
from datetime import datetime
import json

import altair as alt
import pandas as pd
import psycopg
import streamlit as st
from ollama import chat

from workforce_tools import get_workforce_metric
from copilot import run_copilot, clean_response, MODEL
from rag import answer_knowledge_question

st.set_page_config(
    page_title="PeopleIQ | Workforce Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

NAVY = "#142D48"
BLUE = "#28658D"
TEAL = "#0D9488"
MUTED = "#60748A"
METRICS = (
    "headcount", "fte", "absence_rate", "attrition_rate",
    "joiners", "leavers", "net_movement", "payroll",
)
MONTHS = [f"{y}-{m:02d}" for y in range(2023, 2026) for m in range(1, 13)]

st.markdown("""
<style>
:root { --piq-navy: #142D48; --piq-blue: #28658D; }
[data-testid="stAppViewContainer"] { background: #F3F6FA; }
[data-testid="stHeader"] { background: rgba(243,246,250,.95); }
.block-container { max-width: 1480px; padding: 1.5rem 2.5rem 2.5rem; }
[data-testid="stSidebar"] { background: #E8EFF7; border-right: 1px solid #D9E3EF; }
[data-testid="stSidebar"] [data-testid="stSidebarContent"] { padding-top: 1.25rem; }
[data-testid="stSidebar"] [role="radiogroup"] { gap: .35rem; }
[data-testid="stSidebar"] [role="radiogroup"] label {
  padding: .55rem .65rem; border-radius: .5rem; width: 100%;
}
[data-testid="stSidebar"] [role="radiogroup"] label:hover { background: #DCE8F5; }
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
  background: #D5E5F5; font-weight: 650;
}
h1,h2,h3 { color: #142D48; letter-spacing: -.025em; }
[data-testid="stVerticalBlockBorderWrapper"] > div {
  background: #FFFFFF; border-color: #DDE5EF; border-radius: 14px;
}
[data-testid="stMetric"] {
  background: #FFFFFF; border: 1px solid #DDE5EF;
  border-radius: 14px; border-top: 3px solid #28658D;
  padding: .85rem 1.15rem; min-height: 118px;
  box-shadow: 0 3px 12px rgba(20,45,72,.035);
}
[data-testid="stMetricLabel"] p { color: #52677E; font-size: .88rem; }
[data-testid="stMetricValue"] { color: #142D48; font-weight: 650; }
[data-testid="stMetricDelta"] { font-size: .82rem; }
[data-testid="stChatMessage"] {
  background: #FFFFFF; border: 1px solid #E0E7F0; border-radius: 12px;
}
[data-testid="stDataFrame"] { border-radius: 12px; overflow: hidden; }
.stButton button, .stDownloadButton button {
  border-radius: 9px; font-weight: 600;
}
.piq-brand { display: flex; gap: .65rem; align-items: center; margin: .4rem 0 1.4rem; }
.piq-mark {
  background: #142D48; color: #fff; font-size: 1.05rem; font-weight: 750;
  width: 40px; height: 40px; display: grid; place-items: center; border-radius: 10px;
}
.piq-name { font-size: 1.45rem; font-weight: 750; color: #142D48; line-height: 1.15; }
.piq-sub { color: #60748A; font-size: .72rem; margin-top: .2rem; }
.piq-kicker { color: #28658D; font-size: .78rem; font-weight: 700; margin-bottom: .2rem; }
.piq-source { font-size: .79rem; color: #60748A; }
@media (max-width: 800px) {
  .block-container { padding: 1.5rem 1rem 2rem; }
}
</style>
""", unsafe_allow_html=True)

def month_label(month):
    return datetime.strptime(month, "%Y-%m").strftime("%B %Y")


def number(value, decimals=0):
    return "N/A" if value is None else f"{value:,.{decimals}f}"


def percentage(value):
    return "N/A" if value is None else f"{value:.2f}%"


def payroll(value):
    return "N/A" if value is None else f"£{value / 1_000_000:.2f}M"


def comparison(current, previous, kind):
    if current is None or previous is None:
        return None
    change = current - previous
    if kind == "rate":
        return f"{change:+.2f} pp"
    if kind == "pay":
        return f"{change / 1_000_000:+.2f}M GBP"
    if kind == "fte":
        return f"{change:+,.2f}"
    return f"{change:+,.0f}"


with st.sidebar:
    st.markdown(
        '<div class="piq-brand"><div class="piq-mark">Pi</div>'
        '<div><div class="piq-name">PeopleIQ</div>'
        '<div class="piq-sub">Workforce intelligence</div></div></div>',
        unsafe_allow_html=True,
    )
    page = st.radio(
        "Navigation",
        ["Executive Overview", "AI Copilot", "Executive Report", "Knowledge Assistant"],
        label_visibility="collapsed",
    )
    st.divider()
    st.caption("REPORTING PERIOD")
    selected_month = st.selectbox(
        "Reporting month", MONTHS, index=len(MONTHS) - 1,
        format_func=month_label, label_visibility="collapsed",
    )
    with st.expander("Database access", expanded=not bool(st.session_state.get("reader_password"))):
        password = st.text_input(
            "PostgreSQL reader password", type="password", key="reader_password"
        )
    connection_status = st.empty()
    if page == "Knowledge Assistant":
        connection_status.caption("Database not required on this page.")
    elif not password:
        connection_status.info("Enter reader password to continue.")
    st.divider()
    st.caption("Local AI · Qwen3 / Ollama")
    st.caption("Synthetic data · Jan 2023 – Dec 2025")


def connect_db():
    return psycopg.connect(
        host="localhost", port=5432, dbname="peopleiq",
        user="peopleiq_reader", password=password,
        autocommit=True, connect_timeout=5,
    )


def read_metrics(conn, month):
    data = {}
    for metric in METRICS:
        results = get_workforce_metric(conn=conn, metric=metric, month=month)
        data[metric] = results[0]["value"] if results else None
    return data


def read_departments(conn, month, metric):
    rows = get_workforce_metric(
        conn=conn, metric=metric, month=month, group_by="department"
    )
    return pd.DataFrame(rows, columns=["category", "value"])


def require_database():
    if not password:
        st.info("Unlock workforce reporting using the PostgreSQL reader password in the sidebar.")
        st.stop()


def dashboard_data(include_comparison=False):
    require_database()
    previous = {}
    try:
        with connect_db() as conn:
            metrics = read_metrics(conn, selected_month)
            headcount = read_departments(conn, selected_month, "headcount")
            absence = read_departments(conn, selected_month, "absence_rate")
            idx = MONTHS.index(selected_month)
            if include_comparison and idx > 0:
                previous = read_metrics(conn, MONTHS[idx - 1])
        connection_status.success("Database connected")
        return metrics, headcount, absence, previous
    except psycopg.Error:
        connection_status.error("Database unavailable")
        st.error("Could not connect or retrieve data. Check the password and PostgreSQL service.")
        st.stop()


def department_chart(data, label, color, is_rate=False):
    if data.empty:
        st.info("No department data available.")
        return
    fmt = ".2f" if is_rate else ",.0f"
    plot = data.dropna(subset=["value"]).copy()
    if plot.empty:
        st.info("No department data available.")
        return
    plot["value"] = pd.to_numeric(plot["value"], errors="coerce")
    plot = plot.dropna(subset=["value"])
    if plot.empty:
        st.info("No department data available.")
        return
    # Give end labels room inside the plot rather than clipping them.
    plot["end_label"] = plot["value"].map(
        lambda v: f"{v:.2f}%" if is_rate else f"{v:,.0f}"
    )
    limit = max(float(plot["value"].max()) * 1.17, 1.0)
    base = alt.Chart(plot).encode(
        y=alt.Y("category:N", sort=alt.SortField(field="value", order="descending"),
                title=None, axis=alt.Axis(labelLimit=180)),
        x=alt.X("value:Q", title=label, scale=alt.Scale(domain=[0, limit]),
                axis=alt.Axis(format=fmt)),
    )
    bars = base.mark_bar(color=color, cornerRadiusEnd=4).encode(
        tooltip=[
            alt.Tooltip("category:N", title="Department"),
            alt.Tooltip("end_label:N", title=label),
        ]
    )
    labels = base.mark_text(align="left", baseline="middle", dx=5, color=NAVY,
                            fontSize=11).encode(text="end_label:N")
    chart = (
        (bars + labels)
        .properties(height=max(250, len(plot) * 26))
        .configure_view(strokeWidth=0)
        .configure_axis(
            labelColor=MUTED, titleColor=NAVY,
            gridColor="#E7EDF4", domain=False, ticks=False,
            labelFontSize=11, titleFontSize=11,
        )
    )
    st.altair_chart(chart, use_container_width=True)


def read_trend(conn, month):
    """Monthly totals, never a sum of headcount across different months."""
    idx = MONTHS.index(month)
    periods = MONTHS[max(0, idx - 11):idx + 1]
    # Use the existing aggregate reporting view and read-only login.
    # Rate denominators are weighted, not averages of departmental percentages.
    query = """
        SELECT month_start,
               SUM(closing_headcount) AS headcount,
               100.0 * SUM(absence_hours)
                   / NULLIF(SUM(scheduled_hours), 0) AS absence_rate,
               100.0 * SUM(leavers)
                   / NULLIF((SUM(opening_headcount) + SUM(closing_headcount)) / 2.0, 0)
                   AS attrition_rate
        FROM vw_workforce_reporting
        WHERE month_start >= %s::date AND month_start <= %s::date
        GROUP BY month_start
        ORDER BY month_start
    """
    with conn.cursor() as cursor:
        cursor.execute(query, (periods[0] + "-01", month + "-01"))
        rows = cursor.fetchall()
    df = pd.DataFrame(rows, columns=["month", "headcount", "absence_rate", "attrition_rate"])
    df["month"] = pd.to_datetime(df["month"])
    for field in ("headcount", "absence_rate", "attrition_rate"):
        df[field] = pd.to_numeric(df[field], errors="coerce")
    # Keep missing months as missing rather than inventing values or joining gaps.
    return (df.set_index("month")
            .reindex(pd.to_datetime([p + "-01" for p in periods]))
            .rename_axis("month")
            .reset_index())


def trend_chart(data, title, field, color, is_rate):
    if data[field].notna().sum() == 0:
        st.info("No data available for this metric.")
        return
    fmt = ".2f" if is_rate else ",.0f"
    y_axis = alt.Axis(format=fmt, tickCount=4)
    # Rates are numeric percentage values (e.g. 4.80, not 0.048).
    y_title = "%" if is_rate else "Employees"
    plot = data.copy()
    plot["report_value"] = plot[field].map(
        lambda v: "N/A" if pd.isna(v) else
        (f"{v:.2f}%" if is_rate else f"{v:,.0f}")
    )
    chart = (
        alt.Chart(plot)
        .mark_line(color=color, strokeWidth=2.5, point=True)
        .encode(
            x=alt.X("month:T", title=None, axis=alt.Axis(format="%b %y", tickCount=5,
                                                        labelAngle=-30)),
            y=alt.Y(f"{field}:Q", title=y_title, axis=y_axis,
                    scale=alt.Scale(zero=is_rate)),
            tooltip=[
                alt.Tooltip("month:T", format="%B %Y", title="Reporting month"),
                alt.Tooltip("report_value:N", title=title),
            ],
        )
        .properties(height=190)
        .configure_view(strokeWidth=0)
        .configure_axis(labelColor=MUTED, titleColor=NAVY, gridColor="#E7EDF4",
                        domain=False, ticks=False, labelFontSize=10, titleFontSize=10)
    )
    st.altair_chart(chart, use_container_width=True)


def show_trends(month):
    st.subheader("Workforce trends")
    idx = MONTHS.index(month)
    st.caption(
        f"{month_label(MONTHS[max(0, idx - 11)])} – {month_label(month)} · "
        "Monthly actuals · All departments"
    )
    try:
        with connect_db() as conn:
            trend = read_trend(conn, month)
    except psycopg.Error:
        st.warning("Trend data could not be retrieved. Other dashboard metrics are still available.")
        return
    for col, (title, field, color, is_rate) in zip(st.columns(3), [
        ("Headcount", "headcount", BLUE, False),
        ("Absence rate", "absence_rate", TEAL, True),
        ("Attrition rate", "attrition_rate", "#A66B3D", True),
    ]):
        with col:
            with st.container(border=True):
                st.markdown(f"**{title}**")
                trend_chart(trend, title, field, color, is_rate)
                if field == "headcount":
                    st.caption("Headcount axis is zoomed to show monthly variation.")


def page_heading(title, subtitle):
    st.title(title)
    st.caption(subtitle)


# ----- Executive Overview -----
if page == "Executive Overview":
    page_heading("Workforce Overview", f"{month_label(selected_month)} · All departments")
    metrics, department_headcount, department_absence, previous = dashboard_data(True)
    index = MONTHS.index(selected_month)
    if index:
        st.caption(f"Changes vs {month_label(MONTHS[index - 1])} · pp = percentage points")
    else:
        st.caption("First available reporting month · No previous month for comparison.")

    definitions = [
        ("Headcount", "headcount", number, "count"),
        ("Total FTE", "fte", lambda v: number(v, 2), "fte"),
        ("Absence rate", "absence_rate", percentage, "rate"),
        ("Attrition rate", "attrition_rate", percentage, "rate"),
        ("Joiners", "joiners", number, "count"),
        ("Leavers", "leavers", number, "count"),
        ("Net movement", "net_movement", number, "count"),
        ("Gross payroll", "payroll", payroll, "pay"),
    ]
    for start in (0, 4):
        for col, (label, key, formatter, kind) in zip(st.columns(4), definitions[start:start + 4]):
            col.metric(
                label, formatter(metrics[key]),
                delta=comparison(metrics[key], previous.get(key), kind),
                delta_color="off",
            )

    st.subheader("Department performance")
    left, right = st.columns(2)
    with left:
        with st.container(border=True):
            st.markdown("**Headcount by department**")
            department_chart(department_headcount, "Employees", BLUE)
    with right:
        with st.container(border=True):
            st.markdown("**Absence rate by department**")
            department_chart(department_absence, "Absence rate (%)", TEAL, True)

    valid_absence = department_absence.dropna(subset=["value"]).copy()
    if not valid_absence.empty:
        valid_absence["value"] = pd.to_numeric(valid_absence["value"], errors="coerce")
        valid_absence = valid_absence.dropna(subset=["value"])
        if not valid_absence.empty:
            highest = valid_absence.sort_values("value", ascending=False).iloc[0]
            with st.container(border=True):
                st.markdown("**Reporting insight**")
                st.write(
                    f"{highest['category']} recorded the highest departmental absence rate "
                    f"({highest['value']:.2f}%) in {month_label(selected_month)}. "
                    "This identifies an area for further investigation, not a cause."
                )
                st.caption("Calculated directly from reporting data; not generated by AI.")

    show_trends(selected_month)

    st.subheader("Departmental reporting data")
    if not department_headcount.empty and not department_absence.empty:
        department_report = (
            department_headcount.rename(columns={"category": "Department", "value": "Headcount"})
            .merge(
                department_absence.rename(columns={"category": "Department", "value": "Absence Rate (%)"}),
                on="Department",
            )
            .sort_values("Headcount", ascending=False)
        )
        st.dataframe(
            department_report, hide_index=True, use_container_width=True,
            column_config={
                "Headcount": st.column_config.NumberColumn(format="%d"),
                "Absence Rate (%)": st.column_config.NumberColumn(format="%.2f%%"),
            },
        )
        st.download_button(
            "Download department report", department_report.to_csv(index=False),
            file_name=f"workforce_report_{selected_month}.csv", mime="text/csv",
        )
    else:
        st.info("Department reporting data is unavailable for this period.")


# ----- AI Copilot -----
elif page == "AI Copilot":
    page_heading("AI Workforce Copilot", f"Ask about verified workforce metrics · Default period: {month_label(selected_month)}")
    require_database()
    try:
        with connect_db() as conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT 1")
        connection_status.success("Database connected")
    except psycopg.Error:
        connection_status.error("Database unavailable")
        st.error("Check the PostgreSQL service and reader password.")
        st.stop()

    if "messages" not in st.session_state:
        st.session_state.messages = []

    if st.session_state.messages and st.button("Clear conversation", key="clear_copilot"):
        st.session_state.messages = []
        st.rerun()

    st.caption("Responses can contain errors. Verify important figures against the reporting data. Each question is processed independently.")
    suggested = None
    if not st.session_state.messages:
        with st.container(border=True):
            st.markdown("### What would you like to know?")
            st.caption("Choose a suggested question or type your own in the chat box.")
            examples = [
                f"What was the total headcount in {month_label(selected_month)}?",
                f"How many employees joined and left in {month_label(selected_month)}?",
                f"Which department had the highest absence rate in {month_label(selected_month)}?",
                f"What was the monthly attrition rate in {month_label(selected_month)}?",
            ]
            cols = st.columns(2)
            for i, example in enumerate(examples):
                if cols[i % 2].button(example, key=f"suggestion_{i}", use_container_width=True):
                    suggested = example

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    typed = st.chat_input("Ask PeopleIQ about your workforce...")
    question = typed or suggested
    if question:
        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            with st.spinner("Retrieving workforce metrics and preparing your answer..."):
                contextual_question = (
                    f"Default reporting month: {selected_month}. "
                    "Use this default only if the question does not specify a month."
                    f"\nQuestion: {question}"
                )
                try:
                    with connect_db() as conn:
                        answer = run_copilot(conn, contextual_question)
                except Exception:
                    answer = "Unable to complete the request. Check that PostgreSQL and Ollama are running."
            st.markdown(answer)
        st.session_state.messages.append({"role": "assistant", "content": answer})


# ----- Executive Report -----
elif page == "Executive Report":
    page_heading("Executive Report", f"Management summary · {month_label(selected_month)}")
    metrics, _, department_absence, _ = dashboard_data()
    with st.container(border=True):
        st.markdown("**Reporting snapshot**")
        cols = st.columns(3)
        cols[0].metric("Headcount", number(metrics["headcount"]))
        cols[1].metric("Absence rate", percentage(metrics["absence_rate"]))
        cols[2].metric("Gross payroll", payroll(metrics["payroll"]))
        st.caption("Generate a five-section management summary from the selected month's verified metrics.")
        generate = st.button("Generate executive summary", type="primary")

    if generate:
        st.session_state.pop("executive_report", None)
        st.session_state.pop("report_month", None)
        with st.spinner("Preparing your executive report..."):
            report_data = {
                "reporting_month": selected_month,
                "workforce_metrics": metrics,
                "department_absence": department_absence.to_dict(orient="records"),
            }
            prompt = (
                "Generate a concise professional workforce management report using only the supplied data. "
                "Include: 1. Executive Summary; 2. Workforce Movement; 3. Absence and Attrition; "
                "4. Payroll Overview; 5. Areas for Further Investigation. "
                "Absence and attrition values are percentages. Payroll values are in GBP. "
                "Do not invent figures, assume causation, make claims about individual employees, "
                "or claim increases or decreases without comparison data. "
                "Return only the report. Explain any missing data.\nData:\n"
                + json.dumps(report_data, default=str)
            )
            try:
                response = chat(
                    model=MODEL, messages=[{"role": "user", "content": prompt}],
                    think=False, options={"temperature": 0},
                )
                st.session_state.executive_report = clean_response(response.message.content)
                st.session_state.report_month = selected_month
            except Exception:
                st.error("Report generation failed. Check that Ollama is running.")

    if st.session_state.get("report_month") == selected_month and "executive_report" in st.session_state:
        with st.container(border=True):
            st.caption("AI-generated draft · Review before sharing")
            st.markdown(st.session_state.executive_report)
            st.download_button(
                "Download executive summary",
                data=st.session_state.executive_report,
                file_name=f"executive_summary_{selected_month}.md",
                mime="text/markdown",
            )


# ----- Knowledge Assistant -----
else:
    page_heading("Knowledge Assistant", "Workforce KPI definitions, methodology and governance")
    with st.container(border=True):
        st.markdown("**Search the reporting knowledge base**")
        with st.form("knowledge_search"):
            knowledge_question = st.text_input(
                "Your question",
                placeholder="How is monthly attrition calculated?",
            )
            submitted = st.form_submit_button("Search knowledge base", type="primary")
        st.caption("Answers are grounded in PeopleIQ's local documentation using semantic retrieval.")

    if submitted:
        st.session_state.pop("knowledge_result", None)
        st.session_state.pop("knowledge_question", None)
        if not knowledge_question.strip():
            st.warning("Please enter a question.")
        else:
            with st.spinner("Retrieving relevant knowledge..."):
                try:
                    result = answer_knowledge_question(knowledge_question.strip())
                    st.session_state.knowledge_result = result
                    st.session_state.knowledge_question = knowledge_question.strip()
                except Exception:
                    st.error("Knowledge retrieval failed. Check Ollama and the embedding model.")

    if "knowledge_result" in st.session_state:
        result = st.session_state.knowledge_result
        with st.container(border=True):
            st.markdown("### AI Answer")
            st.caption(st.session_state.knowledge_question)
            st.markdown(result["answer"])
        st.subheader("Retrieved sources")
        for source in result["sources"]:
            with st.expander(f"{source['id']} — {source['title']} · {source['similarity_score']:.3f}", expanded=(source is result["sources"][0])):
                st.write(source["content"])
                st.caption(f"Cosine similarity: {source['similarity_score']:.3f}")
        st.caption("Similarity scores measure retrieval relevance, not answer accuracy.")

st.divider()
st.caption("PeopleIQ · Synthetic workforce data · PostgreSQL + Python + Ollama + Streamlit")
