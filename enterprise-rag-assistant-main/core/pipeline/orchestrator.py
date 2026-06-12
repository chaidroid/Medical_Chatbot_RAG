"""Unified RAG pipeline with optional live event callbacks for the UI feed."""

import time
from typing import Callable

from langchain_core.prompts import ChatPromptTemplate

from core.retrieval.hybrid_search import retrieve_documents
from core.sql.text_to_sql import execute_sql_query
from core.pipeline.safety_check import is_query_safe
from core.pipeline.tool_router import route_tools
from core.pipeline.web_search import perform_web_search
from core.pipeline.query_fallback import build_fallback_answer
from core.evaluation.faithfulness_critic import grade_faithfulness
from core.sql.db_paths import resolve_db_path

EventCallback = Callable[[str, str, str], None]


def _emit(on_event: EventCallback | None, phase: str, status: str, detail: str = "") -> None:
    if on_event:
        on_event(phase, status, detail)


def get_unified_answer(
    query,
    vectorstore,
    query_vectorstore,
    local_docs,
    llm,
    groq_client,
    db_path: str | None = None,
    on_event: EventCallback | None = None,
):
    db_path = resolve_db_path(db_path)
    start_time = time.time()
    total_tokens = 0
    contexts = []
    plan = {}

    _emit(on_event, "safety", "running", "Checking query…")
    if not is_query_safe(query, groq_client):
        _emit(on_event, "safety", "blocked", "Query failed safety check")
        return (
            "Security alert: query blocked by safety check.",
            0,
            ["Blocked by safety node"],
            0,
            None,
            False,
            {},
        )
    _emit(on_event, "safety", "ok", "Query approved")

    _emit(on_event, "router", "running", "Choosing data sources…")
    plan = route_tools(query, groq_client, db_path)
    _emit(on_event, "router", "ok", plan.get("reason", ""))

    pdf_context = ""
    sql_context = ""
    web_context = ""

    if plan["use_docs"] and vectorstore and local_docs:
        _emit(on_event, "docs", "running", "Searching medical documents…")
        reranked, _ = retrieve_documents(query, vectorstore, local_docs)
        if reranked:
            pdf_context = "\n\n".join(res["text"] for res in reranked)
            contexts.extend(res["text"] for res in reranked)
            _emit(on_event, "docs", "ok", f"{len(reranked)} chunks retrieved")
        else:
            _emit(on_event, "docs", "error", "No matching document chunks")
    elif plan["use_docs"]:
        _emit(on_event, "docs", "skipped", "Upload documents to enable")
    else:
        _emit(on_event, "docs", "skipped", "Router chose not to use docs")

    if plan["use_sql"]:
        _emit(on_event, "sql", "running", f"Querying `{db_path}`…")
        db_results, raw_sql, _, sql_tokens = execute_sql_query(
            query, groq_client, db_path
        )
        total_tokens += sql_tokens
        if isinstance(db_results, str) and db_results.startswith("Error:"):
            _emit(on_event, "sql", "error", db_results[:120])
        else:
            sql_context = f"SQL: {raw_sql}\nResults: {db_results}"
            contexts.append(sql_context)
            _emit(on_event, "sql", "ok", raw_sql[:120])
    else:
        _emit(on_event, "sql", "skipped", "Router chose not to use SQL")

    if plan["use_web"]:
        search_q = plan.get("web_query") or query
        _emit(on_event, "web", "running", f"Searching: {search_q[:80]}…")
        web_results, _ = perform_web_search(search_q)
        if web_results and not str(web_results).startswith("Failed"):
            web_context = f"Live Web Context: {web_results}"
            contexts.append(web_context)
            _emit(on_event, "web", "ok", "Web results received")
        else:
            _emit(on_event, "web", "error", str(web_results)[:120])
    else:
        _emit(on_event, "web", "skipped", "Router chose not to use web")

    _emit(on_event, "llm", "running", "Generating answer…")
    prompt = ChatPromptTemplate.from_template("""
    You are Medical Assist AI, a clinical data assistant. Answer using ONLY the context below.

    --- DOCUMENT CONTEXT ---
    {pdf_context}

    --- DATABASE CONTEXT ---
    {sql_context}

    --- WEB CONTEXT ---
    {web_context}

    User Question: {query}
    If context is insufficient, say exactly: "I don't have enough information to answer that."
    """)

    res = (prompt | llm).invoke({
        "pdf_context": pdf_context or "No document context retrieved.",
        "sql_context": sql_context or "No database context retrieved.",
        "web_context": web_context or "No web context retrieved.",
        "query": query,
    })

    if hasattr(res, "response_metadata") and "token_usage" in res.response_metadata:
        total_tokens += res.response_metadata["token_usage"].get("total_tokens", 0)

    retrieval_latency = time.time() - start_time
    final_answer = res.content
    is_fallback = False
    _emit(on_event, "llm", "ok", "Answer ready")

    if "I don't have enough information" in final_answer:
        final_answer, is_fallback = build_fallback_answer(query, query_vectorstore)

    _emit(on_event, "evaluate", "running", "Checking faithfulness…")
    if is_fallback:
        evaluation = {
            "score": 100,
            "is_faithful": True,
            "reasoning": "Fallback: suggesting similar past queries.",
        }
    else:
        evaluation = grade_faithfulness(final_answer, contexts, groq_client)
    _emit(on_event, "evaluate", "ok", f"Score {evaluation.get('score', 0)}/100")

    tool_summary = (
        f"Tools: docs={plan['use_docs']}, sql={plan['use_sql']}, "
        f"web={plan['use_web']} — {plan.get('reason', '')}"
    )
    contexts.insert(0, tool_summary)
    if is_fallback:
        contexts.insert(1, "Fallback: semantic search on past_queries collection.")

    return (
        final_answer,
        retrieval_latency,
        contexts,
        total_tokens,
        evaluation,
        is_fallback,
        plan,
    )
