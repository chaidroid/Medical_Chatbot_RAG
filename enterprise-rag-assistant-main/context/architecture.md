# Architecture

## Stack

| Layer | Technology | Role |
|-------|------------|------|
| UI | Streamlit | Sidebar steps + main query panel |
| LLM | Groq (`llama-3.1-8b-instant`, `llama3-70b-8192`) | Generation, routing, SQL, safety, critic |
| Embeddings | HuggingFace `all-MiniLM-L6-v2` | 384-d vectors |
| Vector DB | Qdrant (local path) | `my_documents`, `past_queries` |
| Structured | SQLite | `company_data.db`, `custom_data.db` |
| Sparse | BM25 (`local_docs.pkl`) | Keyword retrieval |
| Rerank | FlashRank | Top passages after hybrid merge |

## Request pipeline

```text
User query
  → safety_check (core/pipeline/safety_check.py)
  → intent_router (DOCS | SQL | BOTH)
  → retrieve_documents (core/retrieval) if DOCS/BOTH
  → execute_sql_query (core/sql) if SQL/BOTH
  → perform_web_search (supplement)
  → LLM answer (LangChain prompt | ChatGroq)
  → query_fallback if insufficient
  → grade_faithfulness (core/evaluation)
```

## Layout

```text
app.py
step_01_authentication/
step_02_engine/          # embeddings, qdrant, llm, vectorstore session
step_03_knowledge_base/  # loaders, ingestion, wipe, structured ingest
step_04_monitoring/
step_05_visualization/
step_06_query/
core/
  retrieval/hybrid_search.py
  pipeline/              # safety, router, web, fallback, orchestrator
  sql/
  evaluation/
scripts/init_hospital_database.py
```

## Data artifacts

| Path | Purpose |
|------|---------|
| `./qdrant_storage/` | Qdrant on-disk store |
| `local_docs.pkl` | Chunk cache for BM25 |
| `company_data.db` | Sample employees/sales |
| `custom_data.db` | User CSV/Excel ingest |
