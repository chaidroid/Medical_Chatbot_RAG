"""Import CSV/Excel into SQLite for text-to-SQL."""

import os
import sqlite3

import pandas as pd


def ingest_structured_file(uploaded_file, db_path: str = "custom_data.db") -> str:
    filename = uploaded_file.name
    ext = os.path.splitext(filename)[1].lower()

    if ext == ".csv":
        df = pd.read_csv(uploaded_file)
    elif ext in (".xlsx", ".xls"):
        df = pd.read_excel(uploaded_file)
    else:
        raise ValueError(f"Unsupported structured file type: {ext}")

    table_name = os.path.splitext(os.path.basename(filename))[0]
    conn = sqlite3.connect(db_path)
    df.to_sql(table_name, conn, if_exists="replace", index=False)
    conn.close()
    return f"Loaded structured data into table '{table_name}'."
