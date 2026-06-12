"""Step 2: Initialize embeddings, Qdrant, LLM, and session vectorstores."""

import streamlit as st

from step_02_engine.embeddings import load_embeddings
from step_02_engine.qdrant_connection import get_qdrant_client
from step_02_engine.llm_clients import create_llm_clients
from step_02_engine.vectorstore_session import (
    ensure_document_vectorstore,
    ensure_query_memory_vectorstore,
)


def bootstrap_engine(groq_api_key: str):
    """Returns (embeddings, llm, groq_client, db_client)."""
    embeddings = load_embeddings()
    llm, groq_client = create_llm_clients(groq_api_key)
    db_client = get_qdrant_client()
    return embeddings, llm, groq_client, db_client


def ensure_vectorstores(db_client, embeddings):
    ensure_document_vectorstore(db_client, embeddings)
    ensure_query_memory_vectorstore(db_client, embeddings)
