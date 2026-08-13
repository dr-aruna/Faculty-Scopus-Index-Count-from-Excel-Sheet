
import re
import pandas as pd


class QueryAgent:

    DEPARTMENTS = [
        "MCA",
        "CSE",
        "ISE",
        "ECE",
        "EEE",
        "ME",
        "CIVIL",
        "AI & ML",
        "AI & DS"
    ]

    def __init__(self, analytics):

        self.analytics = analytics

    # =========================================================
    # MAIN QUERY
    # =========================================================

    def answer(
        self,
        question
    ):

        q = str(
            question
        ).lower().strip()

        if not q:

            return (
                "Please enter a question."
            )

        # -----------------------------------------------------
        # Specific department
        # -----------------------------------------------------

        department = (
            self.detect_department(q)
        )

        if department:

            if (
                "faculty" in q
                or "faculties" in q
                or "teachers" in q
            ):

                return self.faculty_department_query(
                    department
                )

            return self.department_query(
                department
            )

        # -----------------------------------------------------
        # Specific faculty
        # -----------------------------------------------------

        faculty = (
            self.detect_faculty(q)
        )

        if faculty:

            return self.specific_faculty_query(
                faculty
            )

        # -----------------------------------------------------
        # Total publications
        # -----------------------------------------------------

        if (
            "total publication" in q
            or "total paper" in q
            or "how many publication" in q
            or "how many papers" in q
            or "number of publication" in q
        ):

            return self.total_publications()

        # -----------------------------------------------------
        # Journal
        # -----------------------------------------------------

        if (
            "journal" in q
            and (
                "how many" in q
                or "count" in q
                or "total" in q
                or "number" in q
            )
        ):

            return self.journal_count()

        # -----------------------------------------------------
        # Conference
        # -----------------------------------------------------

        if (
            "conference" in q
            and (
                "how many" in q
                or "count" in q
                or "total" in q
                or "number" in q
            )
        ):

            return self.conference_count()

        # -----------------------------------------------------
        # Quartile
        # -----------------------------------------------------

        if "q1" in q:

            return self.quartile_count(
                "Q1"
            )

        if "q2" in q:

            return self.quartile_count(
                "Q2"
            )

        if "q3" in q:

            return self.quartile_count(
                "Q3"
            )

        if "q4" in q:

            return self.quartile_count(
                "Q4"
            )

        # -----------------------------------------------------
        # Highest department
        # -----------------------------------------------------

        if (
            "highest" in q
            and "department" in q
        ):

            return self.highest_department()

        # -----------------------------------------------------
        # Lowest department
        # -----------------------------------------------------

        if (
            (
                "lowest" in q
                or "least" in q
            )
            and "department" in q
        ):

            return self.lowest_department()

        # -----------------------------------------------------
        # Compare departments
        # -----------------------------------------------------

        if (
            "compare" in q
            or "comparison" in q
            or "department wise" in q
            or "department-wise" in q
        ):

            return self.department_comparison()

        # -----------------------------------------------------
        # Faculty ranking
        # -----------------------------------------------------

        if (
            "faculty" in q
            and (
                "highest" in q
                or "top" in q
                or "ranking" in q
                or "rank" in q
            )
        ):

            return self.faculty_ranking()

        # -----------------------------------------------------
        # Faculty count
        # -----------------------------------------------------

        if (
            "faculty" in q
            and (
                "how many" in q
                or "count" in q
                or "number" in q
            )
        ):

            return self.faculty_count()

        # -----------------------------------------------------
        # Year trend
        # -----------------------------------------------------

        if (
            "year" in q
            and (
                "trend" in q
                or "wise" in q
                or "growth" in q
            )
        ):

            return self.year_report()

        # -----------------------------------------------------
        # Search title
        # -----------------------------------------------------

        if (
            "search" in q
            or "find publication" in q
            or "find paper" in q
        ):

            return (
                "Please provide the title, author, "
                "journal or keyword you want to search."
            )

        # -----------------------------------------------------
        # Help
        # -----------------------------------------------------

        return self.help()

    # =========================================================
    # DETECT DEPARTMENT
    # =========================================================

    def detect_department(
        self,
        q
    ):

        aliases = {

            "mca": "MCA",

            "computer applications":
                "MCA",

            "cse": "CSE",

            "computer science":
                "CSE",

            "ise": "ISE",

            "information science":
                "ISE",

            "ece": "ECE",

            "electronics":
                "ECE",

            "eee": "EEE",

            "electrical":
                "EEE",

            "mechanical": "ME",

            "civil": "CIVIL",

            "ai ml": "AI & ML",

            "ai & ml": "AI & ML",

            "artificial intelligence and machine learning":
                "AI & ML",

            "ai ds": "AI & DS",

            "ai & ds": "AI & DS",

            "data science":
                "AI & DS"
        }

        # Longer phrases first

        for alias in sorted(
            aliases,
            key=len,
            reverse=True
        ):

            if alias in q:

                return aliases[
                    alias
                ]

        return None

    # =========================================================
    # DETECT FACULTY
    # =========================================================

    def detect_faculty(
        self,
        q
    ):

        data = (
            self.analytics
            .get_faculty_publication_data()
        )

        if data.empty:

            return None

        faculties = (
            data[
                "Faculty"
            ]
            .dropna()
            .unique()
            .tolist()
        )

        # Exact/substring match

        for faculty in sorted(
            faculties,
            key=len,
            reverse=True
        ):

            faculty_lower = (
                str(faculty)
                .lower()
            )

            if faculty_lower in q:

                return faculty

        return None

    # =========================================================
    # TOTAL PUBLICATIONS
    # =========================================================

    def total_publications(self):

        kpi = (
            self.analytics
            .institute_overview()
        )

        return (
            "### Total DSATM Publications\n\n"
            f"**{kpi['Total Publications']} "
            "unique publications** are available "
            "for DSATM-affiliated authors."
        )

    # =========================================================
    # JOURNAL
    # =========================================================

    def journal_count(self):

        kpi = (
            self.analytics
            .institute_overview()
        )

        return (
            "### Journal Publications\n\n"
            f"**{kpi['Journal Publications']} "
            "unique journal publications**."
        )

    # =========================================================
    # CONFERENCE
    # =========================================================

    def conference_count(self):

        kpi = (
            self.analytics
            .institute_overview()
        )

        return (
            "### Conference Publications\n\n"
            f"**{kpi['Conference Proceedings']} "
            "unique conference/proceedings "
            "publications**."
        )

    # =========================================================
    # QUARTILE
    # =========================================================

    def quartile_count(
        self,
        quartile
    ):

        kpi = (
            self.analytics
            .institute_overview()
        )

        return (
            f"### {quartile} Publications\n\n"
            f"**{kpi[quartile]}** publications "
            f"are classified as {quartile} "
            "in the uploaded data."
        )

    # =========================================================
    # DEPARTMENT QUERY
    # =========================================================

    def department_query(
        self,
        department
    ):

        report = (
            self.analytics
            .department_report()
        )

        if report.empty:

            return (
                "No DSATM department data "
                "was found."
            )

        match = report[
            report[
                "Department"
            ].str.lower()
            ==
            department.lower()
        ]

        if match.empty:

            return (
                f"No data found for "
                f"**{department}**."
            )

        row = match.iloc[0]

        return (
            f"### {department} Publication Analysis\n\n"
            f"- Unique Publications: **{int(row['Publications'])}**\n"
            f"- DSATM Faculty: **{int(row['Faculty Count'])}**\n"
            f"- Journal: **{int(row['Journal'])}**\n"
            f"- Conference Proceedings: **{int(row['Conference Proceedings'])}**\n"
            f"- Citations: **{int(row['Citations'])}**\n"
            f"- Q1: **{int(row['Q1'])}**\n"
            f"- Q2: **{int(row['Q2'])}**\n"
            f"- Q3: **{int(row['Q3'])}**\n"
            f"- Q4: **{int(row['Q4'])}**\n"
            f"- Publications per Faculty: **{row['Publications per Faculty']}**"
        )

    # =========================================================
    # FACULTY DEPARTMENT QUERY
    # =========================================================

    def faculty_department_query(
        self,
        department
    ):

        report = (
            self.analytics
            .faculty_report(
                department
            )
        )

        if report.empty:

            return (
                f"No DSATM faculty records "
                f"were found for {department}."
            )

        return (
            f"### Faculty-wise Publications — {department}\n\n"
            +
            report.to_markdown(
                index=False
            )
        )

    # =========================================================
    # FACULTY RANKING
    # =========================================================

    def faculty_ranking(self):

        report = (
            self.analytics
            .faculty_report()
        )

        if report.empty:

            return (
                "No DSATM faculty data "
                "was found."
            )

        top = report.head(15)

        return (
            "### Top DSATM Faculty by Publications\n\n"
            +
            top.to_markdown(
                index=False
            )
        )

    # =========================================================
    # FACULTY COUNT
    # =========================================================

    def faculty_count(self):

        kpi = (
            self.analytics
            .institute_overview()
        )

        return (
            "### DSATM Faculty Count\n\n"
            f"**{kpi['Total Faculty']}** "
            "unique DSATM faculty members "
            "were identified."
        )

    # =========================================================
    # SPECIFIC FACULTY
    # =========================================================

    def specific_faculty_query(
        self,
        faculty
    ):

        report = (
            self.analytics
            .faculty_report()
        )

        match = report[
            report[
                "Faculty"
            ].str.lower()
            ==
            str(
                faculty
            ).lower()
        ]

        if match.empty:

            return (
                f"No publication record found "
                f"for {faculty}."
            )

        row = match.iloc[0]

        return (
            f"### {row['Faculty']}\n\n"
            f"- Department: **{row['Department']}**\n"
            f"- Publications: **{int(row['Publications'])}**\n"
            f"- Citations: **{int(row['Citations'])}**\n"
            f"- Journal: **{int(row['Journal'])}**\n"
            f"- Conference Proceedings: **{int(row['Conference Proceedings'])}**\n"
            f"- Q1: **{int(row['Q1'])}**\n"
            f"- Q2: **{int(row['Q2'])}**\n"
            f"- Q3: **{int(row['Q3'])}**\n"
            f"- Q4: **{int(row['Q4'])}**"
        )

    # =========================================================
    # HIGHEST DEPARTMENT
    # =========================================================

    def highest_department(self):

        report = (
            self.analytics
            .department_report()
        )

        if report.empty:

            return (
                "No department data "
                "is available."
            )

        row = report.iloc[0]

        return (
            "### Highest Publishing Department\n\n"
            f"**{row['Department']}** has "
            f"**{int(row['Publications'])}** "
            "unique publications."
        )

    # =========================================================
    # LOWEST DEPARTMENT
    # =========================================================

    def lowest_department(self):

        report = (
            self.analytics
            .department_report()
        )

        if report.empty:

            return (
                "No department data "
                "is available."
            )

        row = (
            report
            .sort_values(
                "Publications"
            )
            .iloc[0]
        )

        return (
            "### Lowest Publishing Department\n\n"
            f"**{row['Department']}** has "
            f"**{int(row['Publications'])}** "
            "unique publications."
        )

    # =========================================================
    # DEPARTMENT COMPARISON
    # =========================================================

    def department_comparison(self):

        report = (
            self.analytics
            .department_comparison()
        )

        if report.empty:

            return (
                "No department data "
                "is available."
            )

        return (
            "### DSATM Department Comparison\n\n"
            +
            report.to_markdown(
                index=False
            )
        )

    # =========================================================
    # YEAR REPORT
    # =========================================================

    def year_report(self):

        report = (
            self.analytics
            .year_report()
        )

        if report.empty:

            return (
                "No year-wise data "
                "is available."
            )

        return (
            "### Year-wise Publication Trend\n\n"
            +
            report.to_markdown(
                index=False
            )
        )

    # =========================================================
    # HELP
    # =========================================================

    def help(self):

        return """
### You can ask me questions such as:

#### Institute
- How many publications are there?
- How many journal publications?
- How many conference publications?
- How many faculty members have publications?
- How many Q1 publications are there?

#### Department
- How many publications does MCA have?
- How many publications does CSE have?
- Compare all departments.
- Which department has the highest publications?
- Which department has the lowest publications?
- Show MCA faculty publications.

#### Faculty
- Show faculty-wise publication count.
- Which faculty has the highest publications?
- Show the publications of Dr. XXXXX.
- How many publications does Dr. XXXXX have?

#### Publication type
- How many journals?
- How many conference proceedings?

#### Quartile
- How many Q1 publications?
- Show Q2 publications.
- Which departments have Q1 publications?

#### Trend
- Show year-wise publication trend.
"""
