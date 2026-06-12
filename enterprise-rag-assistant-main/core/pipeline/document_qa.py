"""Answer questions using only uploaded document context."""

import time
from typing import Callable

from langchain_core.prompts import ChatPromptTemplate

from core.retrieval.hybrid_search import retrieve_documents

EventCallback = Callable[[str, str, str], None]


def _emit(on_event: EventCallback | None, phase: str, status: str, detail: str = "") -> None:
    if on_event:
        on_event(phase, status, detail)


def answer_from_documents(
    query: str,
    vectorstore,
    local_docs: list,
    llm,
    on_event: EventCallback | None = None,
) -> tuple[str, float, list[str], int]:
    """Retrieve from indexed docs and generate an answer. No SQL or web."""
    start = time.time()
    tokens = 0

    _emit(on_event, "docs", "running", "Searching your document…")
    reranked, _ = retrieve_documents(query, vectorstore, local_docs)

    if not reranked:
        _emit(on_event, "docs", "error", "No matching text in uploaded files")
        return (
            "I could not find relevant information in your uploaded document.",
            time.time() - start,
            [],
            0,
        )

    context_text = "\n\n".join(res["text"] for res in reranked)
    contexts = [res["text"] for res in reranked]
    _emit(on_event, "docs", "ok", f"{len(reranked)} sections used")

    _emit(on_event, "llm", "running", "Writing answer…")
    prompt = ChatPromptTemplate.from_template("""
    You are Medical Assist AI. Answer the question using ONLY the document excerpts below.
    If the answer is not in the excerpts, say you cannot find it in the uploaded document.

    DOCUMENT EXCERPTS:
    {context}

    QUESTION: {query}
    """)

    res = (prompt | llm).invoke({"context": context_text, "query": query})
    if hasattr(res, "response_metadata") and "token_usage" in res.response_metadata:
        tokens = res.response_metadata["token_usage"].get("total_tokens", 0)

    _emit(on_event, "llm", "ok", "Done")
    return res.content, time.time() - start, contexts, tokens
