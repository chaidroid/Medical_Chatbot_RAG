# Medical Assist AI

## Overview

Streamlit **medical assistant** for hospital staff: **retrieval-augmented Q&A** over clinical documents (PDF, DOCX, TXT, PPTX) plus **SQLite** patient data from the Kaggle hospital dataset and optional **live web** supplement. Answers use **Groq** LLMs; vectors live in local **Qdrant**.

## Goals

1. Accurate answers grounded in uploaded context (hybrid search + rerank).
2. Safe, observable pipeline (safety check, intent routing, faithfulness critic).

## Core user flow

1. Enter **Groq API key** (sidebar step 1).
2. **Upload and process** documents and/or CSV/Excel (step 3).
3. **Ask** by text in the main panel (step 6).
4. Review answer, latency, token count, faithfulness score, retrieved contexts.

## Features

- Hybrid retrieval: Qdrant dense + BM25 sparse → FlashRank top 3
- Intent router: DOCS / SQL / BOTH
- Text-to-SQL on `company_data.db` or `custom_data.db`
- Query fallback via `past_queries` vector collection
- Optional LangSmith tracing
- t-SNE vector map and RAM monitoring in sidebar

## Scope

### In scope

- Local Qdrant persistence (`./qdrant_storage`)
- Document ingestion and brain wipe
- Unified orchestrated pipeline in `core/pipeline/orchestrator.py`

### Out of scope

- Multi-user auth, cloud-hosted Qdrant
- Order/trading or market-data APIs (see parent repo root `context/` for unrelated specs)

## Success criteria

1. Processed documents return relevant answers with faithfulness pass rate acceptable to the user.
2. SQL questions against sample `company_data.db` return correct tabular answers when schema matches.
