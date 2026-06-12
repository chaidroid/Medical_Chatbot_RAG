"""Route user questions to DOCS, SQL, or BOTH data sources."""


def route_intent(query: str, groq_client) -> str:
    router_prompt = f"""
    You are an intelligent router for a medical assistant query system.
    Data sources:
    1. DOCS: Unstructured documents (policies, manuals).
    2. SQL: SQLite database with employees and sales tables.

    Which source(s) are needed? Reply with EXACTLY ONE word: DOCS, SQL, or BOTH.

    User Question: "{query}"
    """

    try:
        response = groq_client.chat.completions.create(
            model="llama3-70b-8192",
            messages=[{"role": "user", "content": router_prompt}],
            temperature=0,
            max_tokens=10,
        )
        intent = response.choices[0].message.content.strip().upper()
        if "BOTH" in intent:
            return "BOTH"
        if "SQL" in intent:
            return "SQL"
        return "DOCS"
    except Exception:
        return "BOTH"
