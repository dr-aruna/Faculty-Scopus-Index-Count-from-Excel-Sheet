import io
import os
import pandas as pd
import matplotlib.pyplot as plt


class AnalyticsAgent:

    def __init__(self, df):

        self.df = df.copy()

        # Filter for DSATM publications only
        if "DSATM Publication" in self.df.columns:
            self.df = self.df[self.df["DSATM Publication"] == True].copy()

        # Ensure Faculty List and Department List columns are present as string representations
        if "Faculty List" not in self.df.columns:
            if "DSATM Faculty" in self.df.columns:
                self.df["Faculty List"] = self.df["DSATM Faculty"].apply(
                    lambda x: "; ".join(x) if isinstance(x, list) else (x if pd.notna(x) else "")
                )
            elif "DSATM Author Department" in self.df.columns:
                self.df["Faculty List"] = self.df["DSATM Author Department"].apply(
                    lambda items: "; ".join(sorted(set(item["Faculty"] for item in items if item.get("Faculty")))) if isinstance(items, list) else ""
                )

        if "Department List" not in self.df.columns:
            if "DSATM Departments" in self.df.columns:
                self.df["Department List"] = self.df["DSATM Departments"].apply(
                    lambda x: "; ".join(x) if isinstance(x, list) else (x if pd.notna(x) else "")
                )
            elif "DSATM Author Department" in self.df.columns:
                self.df["Department List"] = self.df["DSATM Author Department"].apply(
                    lambda items: "; ".join(sorted(set(item["Department"] for item in items if item.get("Department")))) if isinstance(items, list) else ""
                )

        os.makedirs(
            "reports",
            exist_ok=True
        )

    # =========================================================
    # SAFE EXPLODE
    # =========================================================

    def explode_column(
        self,
        column,
        output_column
    ):

        if column not in self.df.columns:

            return pd.DataFrame(
                columns=[
                    "Publication ID",
                    "Title",
                    "Year",
                    "Cited by",
                    "Publication Type",
                    "Venue Type",
                    "Source title",
                    "DOI",
                    "Link",
                    "Quartile",
                    output_column
                ]
            )

        columns = [

            "Publication ID",

            "Title",

            "Year",

            "Cited by",

            "Publication Type",

            "Venue Type",

            "Source title",

            "DOI",

            "Link",

            "Quartile",

            column
        ]

        columns = [
            c
            for c in columns
            if c in self.df.columns
        ]

        temp = self.df[
            columns
        ].copy()

        # Guarantee a single Series

        if isinstance(
            temp[column],
            pd.DataFrame
        ):

            temp[column] = (
                temp[column]
                .replace(
                    "",
                    pd.NA
                )
                .bfill(
                    axis=1
                )
                .iloc[:, 0]
                .fillna("")
            )

        temp[
            output_column
        ] = (

            temp[column]
            .fillna("")
            .astype(str)
            .str.split(
                r";\s*"
            )
        )

        temp = temp.explode(
            output_column
        )

        temp[
            output_column
        ] = (

            temp[
                output_column
            ]
            .fillna("")
            .astype(str)
            .str.strip()
        )

        temp = temp[
            temp[
                output_column
            ] != ""
        ].copy()

        # One publication should count once
        # for a given faculty/department.

        temp = temp.drop_duplicates(
            subset=[
                "Publication ID",
                output_column
            ]
        )

        return temp

    # =========================================================
    # INSTITUTE OVERVIEW
    # =========================================================

    def institute_overview(self):

        faculty = self.explode_column(
            "Faculty List",
            "Faculty"
        )

        department = self.explode_column(
            "Department List",
            "Department"
        )

        return {

            "Total Publications":
                self.df[
                    "Publication ID"
                ].nunique(),

            "Total Faculty":
                faculty[
                    "Faculty"
                ].nunique()
                if "Faculty" in faculty.columns
                else 0,

            "Total Departments":
                department[
                    "Department"
                ].nunique()
                if "Department" in department.columns
                else 0,

            "Total Citations":
                int(
                    pd.to_numeric(
                        self.df[
                            "Cited by"
                        ],
                        errors="coerce"
                    )
                    .fillna(0)
                    .sum()
                ),

            "Journal Publications":
                int(
                    (
                        self.df[
                            "Venue Type"
                        ]
                        == "Journal"
                    ).sum()
                ),

            "Conference Proceedings":
                int(
                    (
                        self.df[
                            "Venue Type"
                        ]
                        == "Conference Proceedings"
                    ).sum()
                ),

            "Q1": int((self.df["Quartile"] == "Q1").sum()),
            "Q2": int((self.df["Quartile"] == "Q2").sum()),
            "Q3": int((self.df["Quartile"] == "Q3").sum()),
            "Q4": int((self.df["Quartile"] == "Q4").sum())
        }

    # =========================================================
    # DEPARTMENT REPORT
    # =========================================================

    def department_report(self):

        departments = self.explode_column(
            "Department List",
            "Department"
        )

        if departments.empty:

            return pd.DataFrame(
                columns=[
                    "Department",
                    "Publications",
                    "Citations",
                    "Faculty Count",
                    "Journal",
                    "Conference Proceedings",
                    "Publications per Faculty",
                    "Avg Citations per Publication"
                ]
            )

        # -----------------------------------------------------
        # FACULTY DATA separately
        # -----------------------------------------------------

        faculty = self.explode_column(
            "Faculty List",
            "Faculty"
        )

        # -----------------------------------------------------
        # Basic publication/citation counts
        # -----------------------------------------------------

        report = (

            departments
            .groupby(
                "Department",
                as_index=False
            )
            .agg(

                Publications=(
                    "Publication ID",
                    "nunique"
                ),

                Citations=(
                    "Cited by",
                    "sum"
                )
            )
        )

        # -----------------------------------------------------
        # Faculty count
        #
        # We associate faculty with departments through the
        # publication records.
        # -----------------------------------------------------

        if (
            not faculty.empty
            and not departments.empty
        ):

            # Publication -> faculty

            faculty_pub = faculty[
                [
                    "Publication ID",
                    "Faculty"
                ]
            ].drop_duplicates()

            # Publication -> department

            dept_pub = departments[
                [
                    "Publication ID",
                    "Department"
                ]
            ].drop_duplicates()

            faculty_department = (
                dept_pub.merge(
                    faculty_pub,
                    on="Publication ID",
                    how="inner"
                )
            )

            faculty_counts = (

                faculty_department
                .groupby(
                    "Department",
                    as_index=False
                )[
                    "Faculty"
                ]
                .nunique()
            )

            faculty_counts = (
                faculty_department
                .groupby(
                    "Department"
                )[
                    "Faculty"
                ]
                .nunique()
                .reset_index(
                    name="Faculty Count"
                )
            )

            report = report.merge(
                faculty_counts,
                on="Department",
                how="left"
            )

        else:

            report[
                "Faculty Count"
            ] = 0

        report[
            "Faculty Count"
        ] = (

            pd.to_numeric(
                report[
                    "Faculty Count"
                ],
                errors="coerce"
            )
            .fillna(0)
            .astype(int)
        )

        # -----------------------------------------------------
        # Journal / Conference
        # -----------------------------------------------------

        publication_types = departments[
            [
                "Department",
                "Publication ID",
                "Venue Type"
            ]
        ].drop_duplicates()

        type_report = (

            publication_types
            .pivot_table(

                index="Department",

                columns="Venue Type",

                values="Publication ID",

                aggfunc="nunique",

                fill_value=0
            )
            .reset_index()
        )

        report = report.merge(
            type_report,
            on="Department",
            how="left"
        )

        # -----------------------------------------------------
        # Quartile Counts
        # -----------------------------------------------------

        quartile_data = departments[
            [
                "Department",
                "Publication ID",
                "Quartile"
            ]
        ].drop_duplicates()

        quartile_report = (
            quartile_data[
                quartile_data["Quartile"].isin(["Q1", "Q2", "Q3", "Q4"])
            ]
            .pivot_table(
                index="Department",
                columns="Quartile",
                values="Publication ID",
                aggfunc="nunique",
                fill_value=0
            )
            .reset_index()
        )

        report = report.merge(
            quartile_report,
            on="Department",
            how="left"
        )

        # -----------------------------------------------------
        # Guarantee columns
        # -----------------------------------------------------

        if "Journal" not in report.columns:

            report["Journal"] = 0

        if (
            "Conference Proceedings"
            not in report.columns
        ):

            report[
                "Conference Proceedings"
            ] = 0

        for q in ["Q1", "Q2", "Q3", "Q4"]:
            if q not in report.columns:
                report[q] = 0

        # -----------------------------------------------------
        # Numeric cleanup
        # -----------------------------------------------------

        report[
            "Journal"
        ] = pd.to_numeric(
            report["Journal"],
            errors="coerce"
        ).fillna(0).astype(int)

        report[
            "Conference Proceedings"
        ] = pd.to_numeric(
            report[
                "Conference Proceedings"
            ],
            errors="coerce"
        ).fillna(0).astype(int)

        for q in ["Q1", "Q2", "Q3", "Q4"]:
            report[q] = pd.to_numeric(
                report[q],
                errors="coerce"
            ).fillna(0).astype(int)

        # -----------------------------------------------------
        # Publications per faculty
        # -----------------------------------------------------

        report[
            "Publications per Faculty"
        ] = (

            report[
                "Publications"
            ]
            /
            report[
                "Faculty Count"
            ].replace(
                0,
                pd.NA
            )

        ).fillna(0).round(2)

        # -----------------------------------------------------
        # Average citations
        # -----------------------------------------------------

        report[
            "Avg Citations per Publication"
        ] = (

            report[
                "Citations"
            ]
            /
            report[
                "Publications"
            ].replace(
                0,
                pd.NA
            )

        ).fillna(0).round(2)

        return (

            report
            .sort_values(
                [
                    "Publications",
                    "Citations"
                ],
                ascending=False
            )
            .reset_index(
                drop=True
            )
        )

    # =========================================================
    # FACULTY REPORT
    # =========================================================

    def faculty_report(
        self,
        department=None
    ):

        faculty = self.explode_column(
            "Faculty List",
            "Faculty"
        )

        if faculty.empty:

            return pd.DataFrame(
                columns=[
                    "Faculty",
                    "Publications",
                    "Citations",
                    "Journal",
                    "Conference Proceedings"
                ]
            )

        # -----------------------------------------------------
        # Department filter
        # -----------------------------------------------------

        if department:

            department_data = (
                self.explode_column(
                    "Department List",
                    "Department"
                )
            )

            valid_publications = set(

                department_data[
                    department_data[
                        "Department"
                    ]
                    .str.contains(
                        department,
                        case=False,
                        na=False,
                        regex=False
                    )
                ][
                    "Publication ID"
                ]
            )

            faculty = faculty[
                faculty[
                    "Publication ID"
                ].isin(
                    valid_publications
                )
            ]

        if faculty.empty:

            return pd.DataFrame()

        # -----------------------------------------------------
        # Basic report
        # -----------------------------------------------------

        report = (

            faculty
            .groupby(
                "Faculty",
                as_index=False
            )
            .agg(

                Publications=(
                    "Publication ID",
                    "nunique"
                ),

                Citations=(
                    "Cited by",
                    "sum"
                )
            )
        )

        # -----------------------------------------------------
        # Journal / conference
        # -----------------------------------------------------

        type_data = (

            faculty[
                [
                    "Faculty",
                    "Publication ID",
                    "Venue Type"
                ]
            ]
            .drop_duplicates()
            .pivot_table(

                index="Faculty",

                columns="Venue Type",

                values="Publication ID",

                aggfunc="nunique",

                fill_value=0
            )
            .reset_index()
        )

        report = report.merge(
            type_data,
            on="Faculty",
            how="left"
        )

        # -----------------------------------------------------
        # Department Mapping
        # -----------------------------------------------------

        departments_df = self.explode_column(
            "Department List",
            "Department"
        )
        if not departments_df.empty and not faculty.empty:
            fac_dept = faculty[["Publication ID", "Faculty"]].merge(
                departments_df[["Publication ID", "Department"]],
                on="Publication ID",
                how="inner"
            )
            fac_dept_mapped = fac_dept.groupby("Faculty")["Department"].apply(
                lambda x: ", ".join(sorted(set(x)))
            ).reset_index()
            report = report.merge(fac_dept_mapped, on="Faculty", how="left")
        else:
            report["Department"] = ""

        # -----------------------------------------------------
        # Quartiles per faculty
        # -----------------------------------------------------

        quartile_data = faculty[
            [
                "Faculty",
                "Publication ID",
                "Quartile"
            ]
        ].drop_duplicates()

        quartile_report = (
            quartile_data[
                quartile_data["Quartile"].isin(["Q1", "Q2", "Q3", "Q4"])
            ]
            .pivot_table(
                index="Faculty",
                columns="Quartile",
                values="Publication ID",
                aggfunc="nunique",
                fill_value=0
            )
            .reset_index()
        )

        report = report.merge(
            quartile_report,
            on="Faculty",
            how="left"
        )

        # -----------------------------------------------------
        # Guarantee columns
        # -----------------------------------------------------

        if "Journal" not in report.columns:

            report["Journal"] = 0

        if (
            "Conference Proceedings"
            not in report.columns
        ):

            report[
                "Conference Proceedings"
            ] = 0

        for q in ["Q1", "Q2", "Q3", "Q4"]:
            if q not in report.columns:
                report[q] = 0

        # -----------------------------------------------------
        # Numeric cleanup
        # -----------------------------------------------------

        report["Journal"] = pd.to_numeric(
            report["Journal"],
            errors="coerce"
        ).fillna(0).astype(int)

        report["Conference Proceedings"] = pd.to_numeric(
            report["Conference Proceedings"],
            errors="coerce"
        ).fillna(0).astype(int)

        for q in ["Q1", "Q2", "Q3", "Q4"]:
            report[q] = pd.to_numeric(
                report[q],
                errors="coerce"
            ).fillna(0).astype(int)

        return (

            report
            .sort_values(
                [
                    "Publications",
                    "Citations"
                ],
                ascending=False
            )
            .reset_index(
                drop=True
            )
        )

    # =========================================================
    # YEAR REPORT
    # =========================================================

    def year_report(self):

        data = self.df.copy()

        data["Year"] = pd.to_numeric(
            data["Year"],
            errors="coerce"
        )

        data = data[
            data["Year"].notna()
        ]

        if data.empty:

            return pd.DataFrame()

        report = (

            data
            .groupby(
                [
                    "Year",
                    "Venue Type"
                ]
            )[
                "Publication ID"
            ]
            .nunique()
            .unstack(
                fill_value=0
            )
            .reset_index()
        )

        if "Journal" not in report.columns:

            report["Journal"] = 0

        if (
            "Conference Proceedings"
            not in report.columns
        ):

            report[
                "Conference Proceedings"
            ] = 0

        report[
            "Total Publications"
        ] = (

            report[
                [
                    "Journal",
                    "Conference Proceedings"
                ]
            ].sum(
                axis=1
            )
        )

        return report.sort_values(
            "Year"
        )

    # =========================================================
    # PUBLICATION TYPE
    # =========================================================

    def publication_type_report(self):

        return (

            self.df
            .groupby(
                [
                    "Publication Type",
                    "Venue Type"
                ]
            )[
                "Publication ID"
            ]
            .nunique()
            .reset_index(
                name="Publications"
            )
            .sort_values(
                "Publications",
                ascending=False
            )
        )

    # =========================================================
    # DEPARTMENT COMPARISON
    # =========================================================

    def department_comparison(self):

        report = self.department_report()

        if report.empty:

            return report

        total_publications = report[
            "Publications"
        ].sum()

        total_citations = report[
            "Citations"
        ].sum()

        if total_publications > 0:

            report[
                "Publication Share %"
            ] = (

                report[
                    "Publications"
                ]
                /
                total_publications
                *
                100

            ).round(2)

        else:

            report[
                "Publication Share %"
            ] = 0

        if total_citations > 0:

            report[
                "Citation Share %"
            ] = (

                report[
                    "Citations"
                ]
                /
                total_citations
                *
                100

            ).round(2)

        else:

            report[
                "Citation Share %"
            ] = 0

        return report

    def dsatm_publications(self):

        return self.df.copy()

    # =========================================================
    # QUARTILE REPORT
    # =========================================================

    def quartile_report(self):

        data = self.df[
            self.df["Quartile"].isin(["Q1", "Q2", "Q3", "Q4"])
        ].copy()

        if data.empty:

            return pd.DataFrame()

        return (
            data
            .groupby(
                "Quartile"
            )[
                "Publication ID"
            ]
            .nunique()
            .reset_index(
                name="Publications"
            )
            .sort_values(
                "Quartile"
            )
        )

    # =========================================================
    # GET FACULTY PUBLICATION DATA
    # =========================================================

    def get_faculty_publication_data(self):

        return self.explode_column("Faculty List", "Faculty")

    # =========================================================
    # SEARCH
    # =========================================================


    def search_publications(
        self,
        search_text
    ):

        search_text = str(
            search_text
        ).strip()

        if not search_text:

            return pd.DataFrame()

        mask = (

            self.df[
                "Title"
            ]
            .astype(str)
            .str.contains(
                search_text,
                case=False,
                na=False,
                regex=False
            )

            |

            self.df[
                "Authors"
            ]
            .astype(str)
            .str.contains(
                search_text,
                case=False,
                na=False,
                regex=False
            )

            |

            self.df[
                "Source title"
            ]
            .astype(str)
            .str.contains(
                search_text,
                case=False,
                na=False,
                regex=False
            )
        )

        columns = [

            "Year",

            "Title",

            "Source title",

            "Publication Type",

            "Venue Type",

            "Cited by",

            "DOI",

            "Link"
        ]

        columns = [
            c
            for c in columns
            if c in self.df.columns
        ]

        return self.df.loc[
            mask,
            columns
        ]

    # =========================================================
    # DEPARTMENT CHART
    # =========================================================

    def department_chart(self):

        data = self.department_report()

        path = (
            "reports/"
            "department_publications.png"
        )

        fig, ax = plt.subplots(
            figsize=(12, 6)
        )

        if not data.empty:

            ax.bar(
                data[
                    "Department"
                ].astype(str),
                data[
                    "Publications"
                ]
            )

            ax.set_title(
                "Department-wise Publications"
            )

            ax.set_ylabel(
                "Number of Publications"
            )

            ax.tick_params(
                axis="x",
                rotation=45
            )

        plt.tight_layout()

        plt.savefig(
            path,
            dpi=160
        )

        plt.close()

        return path

    # =========================================================
    # COMPARISON CHART
    # =========================================================

    def comparison_chart(self):

        data = self.department_comparison()

        path = (
            "reports/"
            "department_comparison.png"
        )

        fig, ax = plt.subplots(
            figsize=(12, 6)
        )

        if not data.empty:

            ax.bar(
                data[
                    "Department"
                ].astype(str),
                data[
                    "Publications per Faculty"
                ]
            )

            ax.set_title(
                "Publications per Faculty"
            )

            ax.set_ylabel(
                "Publications / Faculty"
            )

            ax.tick_params(
                axis="x",
                rotation=45
            )

        plt.tight_layout()

        plt.savefig(
            path,
            dpi=160
        )

        plt.close()

        return path

    # =========================================================
    # EXPORT EXCEL
    # =========================================================

    def export_excel(self):

        output = io.BytesIO()

        with pd.ExcelWriter(
            output,
            engine="openpyxl"
        ) as writer:

            self.df.to_excel(
                writer,
                sheet_name="Publication Data",
                index=False
            )

            self.department_report().to_excel(
                writer,
                sheet_name="Department Report",
                index=False
            )

            self.faculty_report().to_excel(
                writer,
                sheet_name="Faculty Report",
                index=False
            )

            self.year_report().to_excel(
                writer,
                sheet_name="Year Report",
                index=False
            )

            self.publication_type_report().to_excel(
                writer,
                sheet_name="Publication Types",
                index=False
            )

            self.department_comparison().to_excel(
                writer,
                sheet_name="Department Comparison",
                index=False
            )

        output.seek(0)

        return output.getvalue()