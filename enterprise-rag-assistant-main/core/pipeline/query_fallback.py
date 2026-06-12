"""Suggest similar past queries when the LLM cannot answer."""


def build_fallback_answer(query: str, query_vectorstore) -> tuple[str, bool]:
    if not query_vectorstore:
        return (
            "I couldn't find an answer and have no similar past queries yet.",
            True,
        )

    try:
        similar = query_vectorstore.similarity_search(query, k=3)
    except Exception:
        similar = []

    if not similar:
        return (
            "I couldn't find an answer and have no similar past queries yet.",
            True,
        )

    suggestions = "\n".join(
        f"{i + 1}. {doc.page_content}" for i, doc in enumerate(similar)
    )
    return (
        "I couldn't find an exact answer. Did you mean one of these past queries?\n\n"
        f"{suggestions}",
        True,
    )
