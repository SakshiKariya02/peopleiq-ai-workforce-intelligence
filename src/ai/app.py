
import json

import pandas as pd
import psycopg
import streamlit as st
from rag import answer_knowledge_question
from ollama import chat

from workforce_tools import get_workforce_metric
from copilot import run_copilot, clean_response, MODEL


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="PeopleIQ",
    page_icon="📊",
    layout="wide"
)

st.title("PeopleIQ")
st.markdown("### AI-Powered Workforce Intelligence")

st.caption(
    "Enterprise reporting and conversational analytics "
    "powered by PostgreSQL and Ollama."
)


# ==================================================
# SIDEBAR
# ==================================================

with st.sidebar:

    st.header("Configuration")

    password = st.text_input(
        "PostgreSQL reader password",
        type="password"
    )

    months = [
        f"{year}-{month:02d}"
        for year in range(2023, 2026)
        for month in range(1, 13)
    ]

    selected_month = st.selectbox(
        "Reporting month",
        months,
        index=len(months) - 1
    )

    st.divider()

    st.subheader("Technology")

    st.write("Database: PostgreSQL")
    st.write("AI Model: Qwen3 4B")
    st.write("Runtime: Ollama")
    st.write("Data: Synthetic Workforce")

    st.divider()

    if st.button("Clear conversation"):

        st.session_state.messages = []

        st.rerun()


# ==================================================
# DATABASE CONNECTION
# ==================================================

def connect_db():

    return psycopg.connect(
        host="localhost",
        port=5432,
        dbname="peopleiq",
        user="peopleiq_reader",
        password=password,
        autocommit=True,
        connect_timeout=5
    )


if not password:

    st.info(
        "Enter your PostgreSQL reader password "
        "in the sidebar to continue."
    )

    st.stop()


# ==================================================
# DATA RETRIEVAL
# ==================================================

def retrieve_metric(conn, metric):

    results = get_workforce_metric(
        conn=conn,
        metric=metric,
        month=selected_month
    )

    if results:
        return results[0]["value"]

    return None


def format_number(value, decimals=0):

    if value is None:
        return "N/A"

    return f"{value:,.{decimals}f}"


def format_percentage(value):

    if value is None:
        return "N/A"

    return f"{value:.2f}%"


def format_payroll(value):

    if value is None:
        return "N/A"

    return f"£{value / 1_000_000:.2f}M"


try:

    with connect_db() as conn:

        metrics = {
            metric: retrieve_metric(conn, metric)

            for metric in [
                "headcount",
                "fte",
                "joiners",
                "leavers",
                "absence_rate",
                "attrition_rate",
                "net_movement",
                "payroll"
            ]
        }

        department_headcount = pd.DataFrame(
            get_workforce_metric(
                conn=conn,
                metric="headcount",
                month=selected_month,
                group_by="department"
            )
        )

        department_absence = pd.DataFrame(
            get_workforce_metric(
                conn=conn,
                metric="absence_rate",
                month=selected_month,
                group_by="department"
            )
        )

    st.sidebar.success("Database connected")

except psycopg.Error:

    st.error(
        "Database connection or query failed. "
        "Check your password and PostgreSQL service."
    )

    st.stop()


# ==================================================
# APPLICATION TABS
# ==================================================

overview_tab, copilot_tab, report_tab, knowledge_tab = st.tabs([
    "Executive Overview",
    "AI Copilot",
    "Executive Report",
    "Knowledge Assistant"
])


# ==================================================
# TAB 1: EXECUTIVE OVERVIEW
# ==================================================

with overview_tab:

    st.subheader(
        f"Workforce Overview | {selected_month}"
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Headcount",
        format_number(metrics["headcount"])
    )

    col2.metric(
        "Total FTE",
        format_number(metrics["fte"], 2)
    )

    col3.metric(
        "Absence Rate",
        format_percentage(metrics["absence_rate"])
    )

    col4.metric(
        "Attrition Rate",
        format_percentage(metrics["attrition_rate"])
    )

    col5, col6, col7, col8 = st.columns(4)

    col5.metric(
        "Joiners",
        format_number(metrics["joiners"])
    )

    col6.metric(
        "Leavers",
        format_number(metrics["leavers"])
    )

    col7.metric(
        "Net Movement",
        format_number(metrics["net_movement"])
    )

    col8.metric(
        "Gross Payroll",
        format_payroll(metrics["payroll"])
    )

    st.divider()

    left_chart, right_chart = st.columns(2)

    with left_chart:

        st.subheader("Headcount by Department")

        if not department_headcount.empty:

            st.bar_chart(
                department_headcount,
                x="category",
                y="value",
                horizontal=True,
                color="#28658D",
                x_label="Department",
                y_label="Headcount"
            )

        else:
            st.info("No headcount data available.")

    with right_chart:

        st.subheader("Absence Rate by Department")

        if not department_absence.empty:

            st.bar_chart(
                department_absence,
                x="category",
                y="value",
                horizontal=True,
                color="#C87C61",
                x_label="Department",
                y_label="Absence rate (%)"
            )

        else:
            st.info("No absence data available.")

    st.divider()

    st.subheader("Departmental Reporting Data")

    if (
        not department_headcount.empty
        and not department_absence.empty
    ):

        department_report = (
            department_headcount
            .rename(columns={
                "category": "Department",
                "value": "Headcount"
            })
            .merge(
                department_absence.rename(
                    columns={
                        "category": "Department",
                        "value": "Absence Rate (%)"
                    }
                ),
                on="Department"
            )
        )

        st.dataframe(
            department_report,
            hide_index=True
        )

        st.download_button(
            "Download Department Report",
            department_report.to_csv(index=False),
            file_name=(
                f"workforce_report_{selected_month}.csv"
            ),
            mime="text/csv"
        )


# ==================================================
# TAB 2: AI COPILOT
# ==================================================

with copilot_tab:

    st.subheader("AI Workforce Copilot")

    st.caption(
        "Ask questions about headcount, absence, "
        "attrition, workforce movements and payroll."
    )

    if "messages" not in st.session_state:

        st.session_state.messages = []

    if not st.session_state.messages:

        st.info(
            "Example: Which department had "
            "the highest absence rate?"
        )

    # Display previous messages

    for message in st.session_state.messages:

        with st.chat_message(message["role"]):

            st.markdown(message["content"])

    # Accept a new user question

    question = st.chat_input(
        "Ask PeopleIQ about your workforce..."
    )

    if question:

        st.session_state.messages.append({
            "role": "user",
            "content": question
        })

        with st.chat_message("user"):

            st.markdown(question)

        with st.chat_message("assistant"):

            with st.spinner(
                "Analysing workforce data..."
            ):

                contextual_question = (
                    f"Default reporting month: "
                    f"{selected_month}. "
                    f"Use this default only if the "
                    f"question does not specify a month."
                    f"\nQuestion: {question}"
                )

                try:

                    with connect_db() as conn:

                        answer = run_copilot(
                            conn,
                            contextual_question
                        )

                except Exception:

                    answer = (
                        "Unable to complete the request. "
                        "Please check that PostgreSQL "
                        "and Ollama are running."
                    )

                st.markdown(answer)

        st.session_state.messages.append({
            "role": "assistant",
            "content": answer
        })


# ==================================================
# TAB 3: AI EXECUTIVE REPORT
# ==================================================

with report_tab:

    st.subheader("Automated Executive Reporting")

    st.write(
        f"Generate a management summary for "
        f"the selected reporting month: {selected_month}."
    )

    if st.button(
        "Generate Executive Summary",
        type="primary"
    ):

        with st.spinner(
            "Preparing your executive report..."
        ):

            report_data = {
                "reporting_month": selected_month,
                "workforce_metrics": metrics,
                "department_absence": (
                    department_absence.to_dict(
                        orient="records"
                    )
                )
            }

            prompt = """
            Generate a concise professional workforce
            management report using only the supplied data.

            Include the following sections:

            1. Executive Summary
            2. Workforce Movement
            3. Absence and Attrition
            4. Payroll Overview
            5. Areas for Further Investigation

            Absence and attrition values are percentages.
            Payroll values are in GBP.

            Do not invent figures, assume causation,
            or make claims about individual employees.
            Do not claim that increases or decreases
            occurred without comparison data.

            Return only the completed report.

            Data:
            """ + json.dumps(report_data)

            try:

                response = chat(
                    model=MODEL,
                    messages=[
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    think=False,
                    options={"temperature": 0}
                )

                st.session_state.executive_report = (
                    clean_response(
                        response.message.content
                    )
                )

                st.session_state.report_month = (
                    selected_month
                )

            except Exception:

                st.error(
                    "Report generation failed. "
                    "Check that Ollama is running."
                )

    if (
        "executive_report" in st.session_state
        and st.session_state.get("report_month")
        == selected_month
    ):

        st.markdown(
            st.session_state.executive_report
        )

        st.download_button(
            "Download Executive Summary",
            data=st.session_state.executive_report,
            file_name=(
                f"executive_summary_{selected_month}.md"
            ),
            mime="text/markdown"
        )

# ==================================================
# TAB 4: RAG KNOWLEDGE ASSISTANT
# ==================================================

with knowledge_tab:

    st.subheader("PeopleIQ Knowledge Assistant")

    st.caption(
        "Ask questions about workforce KPIs, "
        "reporting methodology, governance "
        "and data definitions."
    )

    knowledge_question = st.text_input(
        "Enter your question",
        placeholder=(
            "How is monthly attrition calculated?"
        )
    )

    if st.button(
        "Search Knowledge Base",
        type="primary"
    ):

        if not knowledge_question.strip():

            st.warning("Please enter a question.")

        else:

            st.session_state.pop(
                "knowledge_result", None
            )

            with st.spinner(
                "Retrieving relevant knowledge..."
            ):

                try:

                    result = answer_knowledge_question(
                        knowledge_question
                    )

                    st.session_state.knowledge_result = result

                    st.session_state.knowledge_question = (
                        knowledge_question
                    )

                except Exception:

                    st.error(
                        "Knowledge retrieval failed. "
                        "Check that Ollama and the "
                        "embedding model are available."
                    )

    if "knowledge_result" in st.session_state:

        result = st.session_state.knowledge_result

        st.divider()

        st.subheader("AI Answer")

        st.caption(
            st.session_state.knowledge_question
        )

        st.markdown(result["answer"])

        st.divider()

        st.subheader("Retrieved Sources")

        for source in result["sources"]:

            with st.expander(
                f"{source['id']} - {source['title']}"
            ):

                st.write(source["content"])

                st.metric(
                    "Cosine Similarity",
                    f"{source['similarity_score']:.3f}"
                )

        st.caption(
            "Similarity scores measure retrieval "
            "relevance, not answer accuracy."
        )


# ==================================================
# FOOTER
# ==================================================

st.divider()

st.caption(
    "PeopleIQ | Synthetic Workforce Dataset | "
    "PostgreSQL + Python + Ollama + Streamlit"
)
