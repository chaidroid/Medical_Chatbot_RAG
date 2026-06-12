# Progress tracker

Update after every meaningful implementation change.

## Current phase

- Stable — reorganized step folders + `core/` modules

## Current goal

- Secure PII filter at ingest + LLM tool router for query pipeline

## Completed

- Removed voice I/O (STT/TTS, `edge-tts`, `core/voice/`)
- Rebranded to **Medical Assist AI** (UI, prompts, docs, LangSmith project name)
- **Hospital SQL DB** from Kaggle (`scripts/init_hospital_database.py` → `hospital_data.db`, table `patients`, 55,500 rows)
- Numbered UI steps: `step_01_authentication` … `step_06_query`
- Backend split: `core/retrieval`, `core/pipeline`, `core/sql`, `core/evaluation`
- **Secure ingest**: `core/security/` + `step_03_knowledge_base/secure_filter.py` (scan → manual crop → redact → chunk)
- **LLM tool router**: `core/pipeline/tool_router.py` — LLM picks docs / SQL / web (web no longer always-on)
- Cursor rules: `.cursor/rules/project-structure.mdc`, `python-rag.mdc`
- Agent docs: `AGENTS.md` + five core context files
- Sample DB script: `scripts/init_company_database.py`
- Removed legacy flat modules (`engine.py`, `unified_logic.py`, etc.)

## In progress

- None

## Next up

- User to add `context/product.md`, `data-sources.md` for domain-specific RAG
- Optional: torch install note if HuggingFace embeddings fail on fresh machines

## Open questions

- Whether root `context/feature-specs/` (Market Scanner) will become a second subproject in this repo

## Architecture decisions

- Local Qdrant path `./qdrant_storage` (not cloud)
- Unified pipeline only (`get_unified_answer`); no separate legacy `get_answer` / `get_sql_answer` UI paths
- BM25 cache in `local_docs.pkl` alongside Qdrant dense index

## Session notes

- Run from `medical-assist-ai/`: `pip install -r requirements.txt`, `python scripts/init_hospital_database.py`, `streamlit run app.py`
