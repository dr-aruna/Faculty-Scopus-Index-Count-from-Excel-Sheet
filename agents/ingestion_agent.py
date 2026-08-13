import os
import re
import pandas as pd
import pdfplumber


class IngestionAgent:

    DSATM_KEYWORDS = [
        "dayananda sagar academy of technology and management",
        "dayananda sagar academy of technology",
        "dayananda sagar academy",
        "dsatm"
    ]

    DEPARTMENT_MAP = {

        "master of computer applications": "MCA",
        "computer applications": "MCA",
        "department of mca": "MCA",
        "mca": "MCA",

        "computer science and engineering": "CSE",
        "computer science & engineering": "CSE",
        "department of cse": "CSE",
        "cse": "CSE",

        "information science and engineering": "ISE",
        "information science & engineering": "ISE",
        "department of ise": "ISE",
        "ise": "ISE",

        "electronics and communication engineering": "ECE",
        "electronics & communication engineering": "ECE",
        "department of ece": "ECE",
        "ece": "ECE",

        "electrical and electronics engineering": "EEE",
        "electrical & electronics engineering": "EEE",
        "department of eee": "EEE",
        "eee": "EEE",

        "mechanical engineering": "ME",
        "department of mechanical engineering": "ME",
        "department of me": "ME",

        "civil engineering": "CIVIL",
        "department of civil engineering": "CIVIL",
        "civil": "CIVIL",

        "artificial intelligence and machine learning": "AI & ML",
        "artificial intelligence & machine learning": "AI & ML",
        "ai and ml": "AI & ML",
        "ai & ml": "AI & ML",

        "artificial intelligence and data science": "AI & DS",
        "artificial intelligence & data science": "AI & DS",
        "ai and data science": "AI & DS",
        "ai & ds": "AI & DS",

        "data science": "AI & DS"
    }

    COLUMN_ALIASES = {

        "Authors": [
            "authors",
            "author",
            "author(s)"
        ],

        "Author full names": [
            "author full names",
            "author names"
        ],

        "Author IDs": [
            "author(s) id",
            "author id",
            "author ids"
        ],

        "Title": [
            "title",
            "document title"
        ],

        "Year": [
            "year",
            "publication year",
            "cover date"
        ],

        "Source title": [
            "source title",
            "source",
            "journal",
            "conference"
        ],

        "Volume": [
            "volume"
        ],

        "Issue": [
            "issue"
        ],

        "Pages": [
            "page",
            "pages"
        ],

        "Cited by": [
            "cited by",
            "cited-by",
            "citations",
            "citation count"
        ],

        "DOI": [
            "doi"
        ],

        "Link": [
            "link",
            "scopus link",
            "url"
        ],

        "Affiliations": [
            "affiliations",
            "affiliation"
        ],

        "Authors with affiliations": [
            "authors with affiliations",
            "author(s) with affiliations",
            "author with affiliations"
        ],

        "Publisher": [
            "publisher"
        ],

        "ISSN": [
            "issn"
        ],

        "ISBN": [
            "isbn"
        ],

        "Document Type": [
            "document type",
            "publication type"
        ],

        "Publication Stage": [
            "publication stage",
            "stage"
        ],

        "Open Access": [
            "open access"
        ],

        "EID": [
            "eid",
            "scopus eid"
        ],

        "Quartile": [
            "quartile",
            "journal quartile",
            "sjr quartile",
            "cite score quartile",
            "quartile rank"
        ]
    }

    # =========================================================
    # MAIN FILE PROCESSOR
    # =========================================================

    def process_file(self, file_path):

        extension = os.path.splitext(
            file_path
        )[1].lower()

        if extension in [".xlsx", ".xls"]:
            df = self.read_excel(file_path)

        elif extension == ".csv":
            df = self.read_csv(file_path)

        elif extension == ".pdf":
            df = self.read_pdf(file_path)

        else:
            raise ValueError(
                "Unsupported file format. "
                "Use Excel, CSV or PDF."
            )

        if df is None or df.empty:
            raise ValueError(
                "No publication records were extracted."
            )

        return self.normalize_data(df)

    # =========================================================
    # EXCEL
    # =========================================================

    def read_excel(self, file_path):

        excel = pd.ExcelFile(file_path)

        usable_sheets = []

        for sheet in excel.sheet_names:

            try:

                df = pd.read_excel(
                    file_path,
                    sheet_name=sheet,
                    dtype=str
                )

                if (
                    df is not None
                    and not df.empty
                    and df.shape[1] >= 2
                ):
                    usable_sheets.append(df)

            except Exception:
                continue

        if not usable_sheets:
            raise ValueError(
                "No usable worksheet was found."
            )

        return max(
            usable_sheets,
            key=lambda x: x.shape[0] * x.shape[1]
        )

    # =========================================================
    # CSV
    # =========================================================

    def read_csv(self, file_path):

        for encoding in [
            "utf-8-sig",
            "utf-8",
            "latin1"
        ]:

            try:

                return pd.read_csv(
                    file_path,
                    dtype=str,
                    encoding=encoding,
                    keep_default_na=False
                )

            except UnicodeDecodeError:
                continue

        raise ValueError(
            "Unable to decode CSV file."
        )

    # =========================================================
    # PDF
    # =========================================================

    def read_pdf(self, file_path):

        tables = []

        with pdfplumber.open(file_path) as pdf:

            for page in pdf.pages:

                try:
                    page_tables = (
                        page.extract_tables()
                    )
                except Exception:
                    page_tables = []

                for table in page_tables:

                    if not table:
                        continue

                    if len(table) < 2:
                        continue

                    header = []

                    for value in table[0]:

                        if value is None:
                            header.append("")
                        else:
                            header.append(
                                str(value).strip()
                            )

                    rows = []

                    for row in table[1:]:

                        if (
                            len(row)
                            != len(header)
                        ):
                            continue

                        rows.append(row)

                    if rows:

                        page_df = pd.DataFrame(
                            rows,
                            columns=header
                        )

                        tables.append(page_df)

        if not tables:

            raise ValueError(
                "No structured table could be extracted "
                "from this PDF. If it is a scanned PDF, "
                "OCR is required."
            )

        return pd.concat(
            tables,
            ignore_index=True
        )

    # =========================================================
    # NORMALIZE COLUMN NAMES
    # =========================================================

    def normalize_columns(self, df):

        df = df.copy()

        df.columns = [
            str(c).strip()
            for c in df.columns
        ]

        rename_map = {}

        for column in df.columns:

            lower = (
                str(column)
                .strip()
                .lower()
            )

            for canonical, aliases in (
                self.COLUMN_ALIASES.items()
            ):

                if lower in [
                    a.lower()
                    for a in aliases
                ]:

                    rename_map[column] = canonical
                    break

        df = df.rename(
            columns=rename_map
        )

        # -----------------------------------------------------
        # Safely remove duplicate columns
        # -----------------------------------------------------

        if df.columns.duplicated().any():

            result = pd.DataFrame(
                index=df.index
            )

            for column in dict.fromkeys(
                df.columns
            ):

                matching = df.loc[
                    :,
                    df.columns == column
                ]

                if matching.shape[1] == 1:

                    result[column] = (
                        matching.iloc[:, 0]
                    )

                else:

                    matching = matching.replace(
                        "",
                        pd.NA
                    )

                    result[column] = (
                        matching
                        .bfill(axis=1)
                        .iloc[:, 0]
                        .fillna("")
                    )

            df = result

        return df

    # =========================================================
    # DSATM CHECK
    # =========================================================

    def is_dsatm_affiliation(self, text):

        if text is None:
            return False

        text = str(text).lower()

        return any(
            keyword in text
            for keyword in self.DSATM_KEYWORDS
        )

    # =========================================================
    # DEPARTMENT NORMALIZATION
    # =========================================================

    def normalize_department(self, text):

        if not text:
            return None

        text = str(text).lower().strip()

        # Longest department names first
        # to prevent "cse" matching incorrectly.

        mappings = sorted(
            self.DEPARTMENT_MAP.items(),
            key=lambda x: len(x[0]),
            reverse=True
        )

        for key, value in mappings:

            if key in text:
                return value

        return None

    # =========================================================
    # AUTHOR CLEANING
    # =========================================================

    def clean_author_name(self, name):

        if not name:
            return ""

        name = str(name).strip()

        name = re.sub(
            r"\[[^\]]*\]",
            "",
            name
        )

        name = re.sub(
            r"\([^)]*\)",
            "",
            name
        )

        name = re.sub(
            r"\s+",
            " ",
            name
        )

        return name.strip(
            " ,;"
        )

    # =========================================================
    # EXTRACT DSATM AUTHORS
    # =========================================================

    def extract_dsatm_authors_from_text(
        self,
        text
    ):

        results = []

        if text is None:
            return results

        text = str(text).strip()

        if not text:
            return results

        # Scopus commonly separates authors/
        # affiliations using semicolons.

        blocks = re.split(
            r";\s*",
            text
        )

        for block in blocks:

            block = block.strip()

            if not block:
                continue

            # -------------------------------------------------
            # CRITICAL:
            # Ignore all non-DSATM affiliations.
            # -------------------------------------------------

            if not self.is_dsatm_affiliation(
                block
            ):
                continue

            department = (
                self.normalize_department(
                    block
                )
            )

            if not department:
                continue

            # Usually author appears before
            # the first comma.

            author_part = block.split(
                ",",
                1
            )[0]

            author = self.clean_author_name(
                author_part
            )

            if not author:
                continue

            item = {
                "Faculty": author,
                "Department": department
            }

            if item not in results:
                results.append(item)

        return results

    # =========================================================
    # EXTRACT USING AUTHORS + AFFILIATIONS
    # =========================================================

    def extract_dsatm_author_department(
        self,
        row
    ):

        text = row.get(
            "Authors with affiliations",
            ""
        )

        results = (
            self.extract_dsatm_authors_from_text(
                text
            )
        )

        # -----------------------------------------------------
        # If Scopus export has separate affiliation data,
        # use it as additional evidence.
        # -----------------------------------------------------

        if not results:

            affiliation = row.get(
                "Affiliations",
                ""
            )

            authors = row.get(
                "Authors",
                ""
            )

            if (
                self.is_dsatm_affiliation(
                    affiliation
                )
                and authors
            ):

                departments = []

                for part in re.split(
                    r";|\n",
                    str(affiliation)
                ):

                    department = (
                        self.normalize_department(
                            part
                        )
                    )

                    if (
                        department
                        and department
                        not in departments
                    ):
                        departments.append(
                            department
                        )

                author_names = re.split(
                    r";\s*",
                    str(authors)
                )

                for i, author in enumerate(
                    author_names
                ):

                    if departments:

                        department = (
                            departments[
                                min(
                                    i,
                                    len(departments) - 1
                                )
                            ]
                        )

                        results.append(
                            {
                                "Faculty":
                                    self.clean_author_name(
                                        author
                                    ),
                                "Department":
                                    department
                            }
                        )

        # Remove empty values

        cleaned = []

        for item in results:

            faculty = item.get(
                "Faculty",
                ""
            )

            department = item.get(
                "Department",
                ""
            )

            if faculty and department:

                if item not in cleaned:
                    cleaned.append(item)

        return cleaned

    # =========================================================
    # PUBLICATION TYPE
    # =========================================================

    def classify_publication_type(
        self,
        row
    ):

        document_type = str(
            row.get(
                "Document Type",
                ""
            )
        ).lower()

        source = str(
            row.get(
                "Source title",
                ""
            )
        ).lower()

        if "conference paper" in document_type:
            return "Conference Paper"

        if "conference review" in document_type:
            return "Conference Proceedings"

        if "article" in document_type:
            return "Journal Article"

        if "review" in document_type:
            return "Review"

        if "book chapter" in document_type:
            return "Book Chapter"

        if "book" in document_type:
            return "Book"

        # Only use source as fallback

        if (
            "proceedings" in source
            or "conference" in source
        ):
            return "Conference Proceedings"

        if (
            "journal" in source
        ):
            return "Journal Article"

        return "Other"

    # =========================================================
    # VENUE TYPE
    # =========================================================

    def classify_venue_type(
        self,
        publication_type
    ):

        if publication_type in [
            "Conference Paper",
            "Conference Proceedings"
        ]:
            return "Conference Proceedings"

        if publication_type in [
            "Journal Article",
            "Review"
        ]:
            return "Journal"

        return "Other"

    # =========================================================
    # QUARTILE
    # =========================================================

    def normalize_quartile(
        self,
        value
    ):

        if value is None:
            return ""

        value = str(value).upper().strip()

        for quartile in [
            "Q1",
            "Q2",
            "Q3",
            "Q4"
        ]:

            if quartile in value:
                return quartile

        return ""

    # =========================================================
    # MAIN NORMALIZATION
    # =========================================================

    def normalize_data(
        self,
        df
    ):

        df = self.normalize_columns(
            df
        ).copy()

        # -----------------------------------------------------
        # Required columns
        # -----------------------------------------------------

        required = [

            "Authors",
            "Author full names",
            "Title",
            "Year",
            "Source title",
            "Cited by",
            "DOI",
            "Link",
            "Affiliations",
            "Authors with affiliations",
            "Document Type",
            "EID",
            "Quartile"
        ]

        for column in required:

            if column not in df.columns:

                df[column] = ""

        # -----------------------------------------------------
        # Guarantee Series, not DataFrame
        # -----------------------------------------------------

        for column in list(df.columns):

            if isinstance(
                df[column],
                pd.DataFrame
            ):

                df[column] = (
                    df[column]
                    .replace(
                        "",
                        pd.NA
                    )
                    .bfill(axis=1)
                    .iloc[:, 0]
                    .fillna("")
                )

        # -----------------------------------------------------
        # Clean all fields
        # -----------------------------------------------------

        for column in df.columns:

            df[column] = (
                df[column]
                .fillna("")
                .astype(str)
                .str.replace(
                    r"\s+",
                    " ",
                    regex=True
                )
                .str.strip()
            )

        # -----------------------------------------------------
        # Numeric fields
        # -----------------------------------------------------

        df["Year"] = pd.to_numeric(
            df["Year"],
            errors="coerce"
        )

        df["Cited by"] = pd.to_numeric(
            df["Cited by"],
            errors="coerce"
        ).fillna(0)

        # -----------------------------------------------------
        # Publication classification
        # -----------------------------------------------------

        df["Publication Type"] = df.apply(
            self.classify_publication_type,
            axis=1
        )

        df["Venue Type"] = (
            df["Publication Type"]
            .apply(
                self.classify_venue_type
            )
        )

        # -----------------------------------------------------
        # Quartile
        # -----------------------------------------------------

        df["Quartile"] = (
            df["Quartile"]
            .apply(
                self.normalize_quartile
            )
        )

        # -----------------------------------------------------
        # DSATM AUTHOR-DEPARTMENT MAPPING
        # -----------------------------------------------------

        df[
            "DSATM Author Department"
        ] = df.apply(
            self.extract_dsatm_author_department,
            axis=1
        )

        # -----------------------------------------------------
        # DSATM faculty
        # -----------------------------------------------------

        df["DSATM Faculty"] = df[
            "DSATM Author Department"
        ].apply(
            lambda items: sorted(
                set(
                    item["Faculty"]
                    for item in items
                    if item.get("Faculty")
                )
            )
        )

        # -----------------------------------------------------
        # DSATM departments
        # -----------------------------------------------------

        df["DSATM Departments"] = df[
            "DSATM Author Department"
        ].apply(
            lambda items: sorted(
                set(
                    item["Department"]
                    for item in items
                    if item.get("Department")
                )
            )
        )

        # -----------------------------------------------------
        # IMPORTANT:
        # We retain all Scopus publications,
        # but institutional analytics use only
        # publications having DSATM authors.
        # -----------------------------------------------------

        df["DSATM Publication"] = (
            df["DSATM Faculty"]
            .apply(
                lambda x:
                len(x) > 0
            )
        )

        # -----------------------------------------------------
        # Remove rows without title
        # -----------------------------------------------------

        df = df[
            df["Title"]
            .astype(str)
            .str.strip()
            .ne("")
        ].copy()

        # -----------------------------------------------------
        # Deduplicate
        # -----------------------------------------------------

        has_eid = (
            df["EID"]
            .astype(str)
            .str.strip()
            .ne("")
        )

        if has_eid.any():

            df = df.drop_duplicates(
                subset=["EID"],
                keep="first"
            )

        else:

            df = df.drop_duplicates(
                subset=[
                    "Title",
                    "Year"
                ],
                keep="first"
            )

        df = df.reset_index(
            drop=True
        )

        # -----------------------------------------------------
        # Publication ID
        # -----------------------------------------------------

        df["Publication ID"] = range(
            1,
            len(df) + 1
        )

        return df