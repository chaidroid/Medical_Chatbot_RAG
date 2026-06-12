"""Generate and execute SQL from natural language (with retry on errors)."""

import sqlite3
import time

from core.sql.schema_reader import get_database_schema
from core.sql.db_paths import resolve_db_path
from core.engine.models import SQL_MODEL


def execute_sql_query(query, groq_client, db_path: str | None = None):
    db_path = resolve_db_path(db_path)
    start_time = time.time()
    schema = get_database_schema(db_path)

    sql_prompt = f"""
You are an expert SQLite developer.
Here is the database schema:
{schema}

Write a valid SQLite query to answer the following question: "{query}"

Rules:
- Return ONLY the raw SQL query.
- Do not include markdown blocks, backticks, or the word 'sql'.
- Do not include any explanations.
- Ensure the query is valid and matches the schema exactly.
"""

    try:
        messages = [{"role": "user", "content": sql_prompt}]
        raw_sql = ""
        db_results = None
        total_tokens = 0

        for attempt in range(1, 4):
            sql_response = groq_client.chat.completions.create(
                model=SQL_MODEL,
                messages=messages,
                temperature=0,
            )
            total_tokens += sql_response.usage.total_tokens
            raw_sql = sql_response.choices[0].message.content.strip()
            raw_sql = raw_sql.replace("```sql", "").replace("```", "").strip()

            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            try:
                cursor.execute(raw_sql)
                db_results = cursor.fetchall()
                conn.close()
                break
            except sqlite3.Error as e:
                conn.close()
                if attempt == 3:
                    raise Exception(
                        f"Failed to generate valid SQL after 3 attempts. Last error: {e}"
                    ) from e
                messages.append({"role": "assistant", "content": raw_sql})
                messages.append({
                    "role": "user",
                    "content": (
                        f"The query failed with SQLite error: {e}\n"
                        "Fix the query. Return ONLY raw SQL."
                    ),
                })

        return db_results, raw_sql, time.time() - start_time, total_tokens

    except Exception as e:
        return f"Error: {str(e)}", "", time.time() - start_time, 0
