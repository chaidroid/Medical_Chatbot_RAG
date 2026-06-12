"""Read SQLite table/column metadata for text-to-SQL prompts."""

import sqlite3

from core.sql.db_paths import resolve_db_path


def get_database_schema(db_path: str | None = None) -> str:
    db_path = resolve_db_path(db_path)
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()

    schema_lines = []
    for (table_name,) in tables:
        cursor.execute(f"PRAGMA table_info({table_name});")
        columns = cursor.fetchall()
        column_details = [f"{col[1]} ({col[2]})" for col in columns]
        schema_lines.append(
            f"Table: {table_name} | Columns: {', '.join(column_details)}"
        )

    conn.close()
    return "\n".join(schema_lines)


def get_router_db_context(db_path: str | None = None) -> str:
    """Schema + sample rows for the LLM tool router."""
    db_path = resolve_db_path(db_path)
    if not _db_exists(db_path):
        return "No SQLite database loaded yet (upload CSV/Excel or run init script)."

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [row[0] for row in cursor.fetchall()]

    lines = []
    for table_name in tables:
        cursor.execute(f"PRAGMA table_info({table_name});")
        columns = cursor.fetchall()
        col_desc = ", ".join(f"{c[1]} ({c[2]})" for c in columns)
        lines.append(f"  - Table `{table_name}`: {col_desc}")
        try:
            cursor.execute(f"SELECT * FROM {table_name} LIMIT 2")
            rows = cursor.fetchall()
            if rows:
                lines.append(f"    Sample rows: {rows}")
        except sqlite3.Error:
            pass

    conn.close()
    return "\n".join(lines)


def _db_exists(db_path: str) -> bool:
    import os

    return os.path.isfile(db_path)
