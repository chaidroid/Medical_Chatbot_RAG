"""LLM decides which tools to call: docs retrieval, SQL, web search."""

import json
import re

from core.sql.schema_reader import get_router_db_context
from core.sql.db_paths import resolve_db_path


def route_tools(query: str, groq_client, db_path: str | None = None) -> dict:
    db_path = resolve_db_path(db_path)
    """
    Ask the LLM which tools to invoke. Returns:
        use_docs, use_sql, use_web (bool)
        web_query (str|None) — search string for DuckDuckGo
        reason (str)
    """
    db_context = get_router_db_context(db_path)
    prompt = f"""
You are a tool router for Medical Assist AI (hospital documents + patient database). The user asked a question.
Decide which tools are needed. Reply with JSON ONLY (no markdown):

{{
  "use_docs": true or false,
  "use_sql": true or false,
  "use_web": true or false,
  "web_query": "search string if use_web else null",
  "reason": "one sentence why"
}}

Available tools:
1. DOCS — hybrid search over uploaded PDF/DOCX/TXT transcripts in the vector DB.
2. SQL — SQLite database:
{db_context}
3. WEB — live DuckDuckGo search. Use only when the answer needs external/current
   public information not in docs or SQL (news, definitions, public facts).

Rules:
- use_docs=true for policies, manuals, internal document content.
- use_sql=true for counts, sums, averages, filters on hospital patient data
  (table `patients`: patient_name, age, gender, medical_condition, hospital,
  billing_amount, insurance_provider, admission_type, length_of_stay, etc.).
- use_web=false unless external live data is clearly required.
- At least one tool should be true.
- web_query should be a focused search phrase when use_web is true.

User question: "{query}"
"""

    default = {
        "use_docs": True,
        "use_sql": False,
        "use_web": False,
        "web_query": None,
        "reason": "Default: document retrieval only.",
    }

    try:
        response = groq_client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=256,
        )
        raw = response.choices[0].message.content.strip()
        data = _parse_json_block(raw)
        return {
            "use_docs": bool(data.get("use_docs", True)),
            "use_sql": bool(data.get("use_sql", False)),
            "use_web": bool(data.get("use_web", False)),
            "web_query": data.get("web_query") if data.get("use_web") else None,
            "reason": str(data.get("reason", "")),
        }
    except Exception:
        return default


def _parse_json_block(raw: str) -> dict:
    cleaned = raw.strip()
    if "```" in cleaned:
        match = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned)
        if match:
            cleaned = match.group(1).strip()
    return json.loads(cleaned)
