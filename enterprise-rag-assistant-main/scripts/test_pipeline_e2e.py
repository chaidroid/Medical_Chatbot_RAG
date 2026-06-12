"""
End-to-end pipeline test (no Streamlit UI).
Requires GROQ_API_KEY in .env and hospital_data.db present.

  python scripts/test_pipeline_e2e.py
"""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from dotenv import load_dotenv

load_dotenv(os.path.join(ROOT, ".env"))

from step_02_engine.llm_clients import create_llm_clients
from core.pipeline.orchestrator import get_unified_answer
from core.sql.db_paths import HOSPITAL_DB


def main() -> None:
    key = os.environ.get("GROQ_API_KEY", "").strip()
    if not key:
        print("FAIL: GROQ_API_KEY not set in .env")
        sys.exit(1)
    if not os.path.isfile(os.path.join(ROOT, HOSPITAL_DB)):
        print(f"FAIL: {HOSPITAL_DB} missing — run init_hospital_database.py")
        sys.exit(1)

    llm, groq_client = create_llm_clients(key)
    events: list[tuple[str, str, str]] = []

    def on_event(phase, status, detail=""):
        events.append((phase, status, detail))
        print(f"  [{phase}] {status}: {detail[:80]}")

    queries = [
        "How many patients have Diabetes?",
        "What is the average billing amount for Cancer patients?",
    ]

    passed = 0
    for q in queries:
        print(f"\n=== Query: {q}")
        events.clear()
        answer, latency, contexts, tokens, evaluation, fallback, plan = get_unified_answer(
            query=q,
            vectorstore=None,
            query_vectorstore=None,
            local_docs=[],
            llm=llm,
            groq_client=groq_client,
            db_path=HOSPITAL_DB,
            on_event=on_event,
        )
        sql_ok = any(p == "sql" and s == "ok" for p, s, _ in events)
        ok = (
            answer
            and not answer.startswith("Security alert")
            and not answer.startswith("I couldn't find")
            and evaluation is not None
            and plan.get("use_sql")
            and sql_ok
        )
        print(f"  SQL ok: {sql_ok} | Latency: {latency:.2f}s | Tokens: {tokens}")
        print(f"  Answer: {answer[:200]}…")
        if ok:
            passed += 1
            print("  PASS")
        else:
            print("  FAIL")

    print(f"\n=== {passed}/{len(queries)} passed ===")
    sys.exit(0 if passed == len(queries) else 1)


if __name__ == "__main__":
    main()
