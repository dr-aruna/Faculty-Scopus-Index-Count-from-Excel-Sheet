import os
import pandas as pd
import streamlit as st

from agents.ingestion_agent import IngestionAgent
from agents.analytics_agent import AnalyticsAgent
from agents.query_agent import QueryAgent


# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="DSATM Scopus Publication Analytics",
    page_icon="🎓",
    layout="wide"
)


# ============================================================
# SESSION STATE
# ============================================================

if "active_df" not in st.session_state:

    st.session_state.active_df = None

if "file_name" not in st.session_state:

    st.session_state.file_name = ""


# ============================================================
# AGENTS
# ============================================================

ingestion_agent = IngestionAgent()


# ============================================================
# TITLE
# ============================================================

st.title(
    "🎓 DSATM Scopus Publication Analytics Manager"
)

st.caption(
    "Publication analytics based on DSATM-affiliated "
    "authors only"
)


# ============================================================
# SIDEBAR
# ============================================================

st.sidebar.header(
    "📥 Upload Publication Data"
)

uploaded_file = st.sidebar.file_uploader(
    "Upload Scopus Excel / CSV / PDF",
    type=[
        "xlsx",
        "xls",
        "csv",
        "pdf"
    ]
)


# ============================================================
# PROCESS UPLOAD
# ============================================================

if uploaded_file is not None:

    os.makedirs(
        "data",
        exist_ok=True
    )

    file_path = os.path.join(
        "data",
        uploaded_file.name
    )

    with open(
        file_path,
        "wb"
    ) as file:

        file.write(
            uploaded_file.getbuffer()
        )

    # Prevent repeated processing

    if (
        st.session_state.file_name
        != uploaded_file.name
    ):

        try:

            with st.spinner(
                "Extracting and analysing publication data..."
            ):

                processed_df = (
                    ingestion_agent
                    .process_file(
                        file_path
                    )
                )

                st.session_state.active_df = (
                    processed_df
                )

                st.session_state.file_name = (
                    uploaded_file.name
                )

            st.sidebar.success(
                "File processed successfully."
            )

        except Exception as error:

            st.session_state.active_df = None

            st.sidebar.error(
                f"Processing error: {error}"
            )


# ============================================================
# NO DATA
# ============================================================

if st.session_state.active_df is None:

    st.info(
        "👈 Upload a Scopus Excel, CSV or PDF file "
        "from the sidebar to begin."
    )

    st.markdown(
        """
### Expected Scopus fields

The system works best with Scopus export fields such as:

- Authors
- Author full names
- Title
- Year
- Source title
- Cited by
- DOI
- Affiliations
- Authors with affiliations
- Document Type
- EID
- Quartile

### Important

Only authors whose affiliation contains **DSATM / Dayananda Sagar Academy of Technology and Management** are considered for:

- Faculty analysis
- Department analysis
- Faculty counts
- Department counts

External university authors are ignored.
"""
    )

    st.stop()


# ============================================================
# ANALYTICS
# ============================================================

df = st.session_state.active_df

analytics = AnalyticsAgent(
    df
)

query_agent = QueryAgent(
    analytics
)


# ============================================================
# KPI
# ============================================================

kpi = (
    analytics
    .institute_overview()
)


st.success(
    f"Loaded: {st.session_state.file_name}"
)


c1, c2, c3, c4, c5, c6 = st.columns(6)


c1.metric(
    "Unique Publications",
    kpi["Total Publications"]
)

c2.metric(
    "DSATM Faculty",
    kpi["Total Faculty"]
)

c3.metric(
    "Departments",
    kpi["Total Departments"]
)

c4.metric(
    "Citations",
    kpi["Total Citations"]
)

c5.metric(
    "Journals",
    kpi["Journal Publications"]
)

c6.metric(
    "Conferences",
    kpi["Conference Proceedings"]
)


# ============================================================
# TABS
# ============================================================

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(
    [
        "🏢 Department Analysis",
        "👩‍🏫 Faculty Analysis",
        "📊 Publication Analysis",
        "📈 Trends",
        "💬 Natural Language Query",
        "📥 Download Reports"
    ]
)


# ============================================================
# TAB 1 - DEPARTMENT
# ============================================================

with tab1:

    st.subheader(
        "DSATM Department-wise Publication Analysis"
    )

    dept_df = (
        analytics
        .department_report()
    )

    if dept_df.empty:

        st.warning(
            "No DSATM department mapping was found."
        )

    else:

        st.dataframe(
            dept_df,
            use_container_width=True,
            hide_index=True
        )

        st.subheader(
            "Department Comparison"
        )

        chart_path = (
            analytics
            .department_chart()
        )

        st.image(
            chart_path,
            use_container_width=True
        )

        st.info(
            "Note: department contribution counts can "
            "sum to more than the number of unique "
            "institutional publications when a paper has "
            "DSATM authors from multiple departments. "
            "The KPI 'Unique Publications' counts each "
            "paper only once."
        )


# ============================================================
# TAB 2 - FACULTY
# ============================================================

with tab2:

    st.subheader(
        "DSATM Faculty-wise Publication Analysis"
    )

    faculty_df = (
        analytics
        .faculty_report()
    )

    if faculty_df.empty:

        st.warning(
            "No DSATM faculty records were identified."
        )

    else:

        department_filter = st.selectbox(
            "Filter by Department",
            [
                "All Departments"
            ]
            +
            sorted(
                faculty_df[
                    "Department"
                ]
                .dropna()
                .unique()
                .tolist()
            )
        )

        if (
            department_filter
            != "All Departments"
        ):

            faculty_df = (
                analytics
                .faculty_report(
                    department_filter
                )
            )

        st.dataframe(
            faculty_df,
            use_container_width=True,
            hide_index=True
        )


# ============================================================
# TAB 3 - PUBLICATIONS
# ============================================================

with tab3:

    st.subheader(
        "DSATM Publication Records"
    )

    dsatm_df = (
        analytics
        .dsatm_publications()
    )

    search_text = st.text_input(
        "Search title / author / journal",
        placeholder="Enter keyword..."
    )

    if search_text:

        display_df = (
            analytics
            .search_publications(
                search_text
            )
        )

    else:

        display_df = dsatm_df.copy()

    columns = [
        "Publication ID",
        "Year",
        "Title",
        "Source title",
        "Publication Type",
        "Venue Type",
        "Quartile",
        "Cited by",
        "DOI"
    ]

    columns = [
        c
        for c in columns
        if c in display_df.columns
    ]

    st.dataframe(
        display_df[
            columns
        ],
        use_container_width=True,
        hide_index=True
    )


# ============================================================
# TAB 4 - TRENDS
# ============================================================

with tab4:

    st.subheader(
        "Year-wise Publication Trend"
    )

    year_df = (
        analytics
        .year_report()
    )

    if year_df.empty:

        st.warning(
            "No year-wise data available."
        )

    else:

        st.dataframe(
            year_df,
            use_container_width=True,
            hide_index=True
        )

        chart_data = (
            year_df
            .set_index("Year")[
                [
                    "Journal",
                    "Conference Proceedings"
                ]
            ]
        )

        st.line_chart(
            chart_data
        )

    st.subheader(
        "Quartile Distribution"
    )

    quartile_df = (
        analytics
        .quartile_report()
    )

    if quartile_df.empty:

        st.info(
            "No Q1/Q2/Q3/Q4 information was found "
            "in the uploaded dataset."
        )

    else:

        st.dataframe(
            quartile_df,
            use_container_width=True,
            hide_index=True
        )


# ============================================================
# TAB 5 - NATURAL LANGUAGE
# ============================================================

with tab5:

    st.subheader(
        "💬 Ask the Publication Analytics Agent"
    )

    st.write(
        "Ask questions in normal language. "
        "The answer is calculated directly from "
        "the uploaded publication dataset."
    )

    examples = [

        "How many publications are there?",

        "How many publications does MCA have?",

        "How many journal publications are there?",

        "How many conference publications are there?",

        "Which department has the highest publications?",

        "Compare all departments.",

        "Show MCA faculty publications.",

        "Which faculty has the highest publications?",

        "How many Q1 publications are there?",

        "Show year-wise publication trend."
    ]

    st.markdown(
        "**Example questions:**"
    )

    for example in examples:

        st.write(
            f"• {example}"
        )

    question = st.text_input(
        "Enter your question:",
        placeholder=(
            "Example: Which department has "
            "the highest number of publications?"
        ),
        key="natural_language_question"
    )

    if question:

        with st.spinner(
            "Analysing..."
        ):

            try:

                answer = (
                    query_agent
                    .answer(
                        question
                    )
                )

                st.markdown(
                    answer
                )

            except Exception as error:

                st.error(
                    f"Query error: {error}"
                )


# ============================================================
# TAB 6 - DOWNLOAD
# ============================================================

with tab6:

    st.subheader(
        "📥 Download Analytical Reports"
    )

    excel_data = (
        analytics
        .export_excel()
    )

    st.download_button(
        label="📥 Download Complete Excel Report",
        data=excel_data,
        file_name=(
            "DSATM_Scopus_Analytics_Report.xlsx"
        ),
        mime=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        )
    )

    st.markdown(
        """
The Excel report contains:

1. DSATM Publications
2. Department Report
3. Faculty Report
4. Department Comparison
5. Year-wise Trend
6. Publication Types
7. Quartile Report
"""
    )