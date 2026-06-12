## Medical Assist AI

Python **Streamlit** medical assistant: hospital patient SQL, document RAG with **Qdrant**, **Groq** LLM, hybrid retrieval.

**Run:** `streamlit run app.py` (or `run.bat`) from this directory.  
**Rules:** `.cursor/rules/project-structure.mdc`, `.cursor/rules/python-rag.mdc`

---

## Read these five files first (in order)

| # | File | Purpose |
|---|------|---------|
| 1 | [`context/project-overview.md`](context/project-overview.md) | Product scope, user flow, features |
| 2 | [`context/architecture.md`](context/architecture.md) | Modules, pipeline, data stores |
| 3 | [`context/code-standards.md`](context/code-standards.md) | Python layout and conventions |
| 4 | [`context/ai-workflow-rules.md`](context/ai-workflow-rules.md) | How to implement and split work |
| 5 | [`context/progress-tracker.md`](context/progress-tracker.md) | Current phase, done, next, open questions |

Optional: [`context/pipeline-flow.md`](context/pipeline-flow.md) (diagram), plus `product.md`, `data-sources.md`, etc. as you add them.

---

## Folder map (do not invent new top-level names)

| UI step | Folder | Notes |
|---------|--------|--------|
| 1 | `step_01_authentication/` | Groq + optional LangSmith keys |
| 2 | `step_02_engine/` | Embeddings, Qdrant, LLM, session vectorstores |
| 3 | `step_03_knowledge_base/` | Upload, chunk, index, structured CSV/Excel |
| 4 | `step_04_monitoring/` | RAM metrics |
| 5 | `step_05_visualization/` | t-SNE map |
| 6 | `step_06_query/` | Query UI, metrics |

| Backend | Folder |
|---------|--------|
| Retrieval | `core/retrieval/` |
| Pipeline | `core/pipeline/` (safety, router, web, orchestrator) |
| SQL | `core/sql/` |
| Evaluation | `core/evaluation/` |
Entry point: **`app.py`** wires steps only — no RAG logic inline.

---

## Protected / sensitive

- Do not commit API keys (`.env`, sidebar secrets).
- Do not delete `qdrant_storage/` or `local_docs.pkl` without user intent (wipe uses sidebar).
- Sample DB: `company_data.db` — regenerate with `python scripts/init_company_database.py`.

---

## After changes

Update [`context/progress-tracker.md`](context/progress-tracker.md) when you finish a feature-sized unit of work.
