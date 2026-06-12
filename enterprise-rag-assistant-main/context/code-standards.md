# Code standards

## General

- One responsibility per file; split modules around ~120 lines.
- Match import style: `from core.pipeline.orchestrator import get_unified_answer`.
- Comments only for non-obvious security or business rules.
- Remove dead code and unused imports when touching a file.

## Python / Streamlit

- Keep **`app.py`** as wiring only — call `render_*` from step packages.
- Use `@st.cache_resource` for embeddings and Qdrant client (`step_02_engine/`).
- Session keys: `vectorstore`, `query_vectorstore`, `active_db`.

## RAG

- Retrieval: dense k=5 + sparse k=5 → dedupe → FlashRank top 3.
- Answers must use retrieved context; orchestrator template enforces grounding.
- Do not log API keys.

## Adding features

- UI step → extend the matching `step_XX_*` package (new file if needed).
- Backend logic → `core/<area>/`, never duplicate in step folders.
- Update `context/architecture.md` and `progress-tracker.md` for structural changes.

## Dependencies

- Pin new packages in `requirements.txt`.
- Groq models: fast path `llama-3.1-8b-instant`; routing/SQL `llama3-70b-8192`.
