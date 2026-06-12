"""Step 3: Sidebar UI for secure filter, uploads, processing, and brain wipe."""

import time

import streamlit as st

from step_03_knowledge_base.document_loaders import load_documents_from_uploads
from step_03_knowledge_base.vector_ingestion import ingest_documents_into_qdrant
from step_03_knowledge_base.structured_ingest import ingest_structured_file
from step_03_knowledge_base.database_wipe import wipe_knowledge_base
from step_03_knowledge_base.secure_filter import render_secure_document_filter


def render_advanced_sidebar(db_client, embeddings, groq_client) -> None:
    """Collapsed sidebar tools — PII scan, wipe, structured data."""
    st.sidebar.header("Advanced tools")

    if st.sidebar.button("Wipe Entire Brain"):
        wipe_knowledge_base(db_client)
        if "vectorstore" in st.session_state:
            del st.session_state.vectorstore
        st.sidebar.success("Knowledge base cleared.")
        time.sleep(1)
        st.rerun()

    render_secure_document_filter(db_client, embeddings, groq_client)

    st.sidebar.divider()
    st.sidebar.caption("Quick ingest (skip secure filter — not recommended)")

    uploaded_docs = st.sidebar.file_uploader(
        "Direct upload (no PII scan)",
        accept_multiple_files=True,
        type=["pdf", "docx", "txt", "pptx"],
        key="direct_doc_uploader",
    )

    if st.sidebar.button("Process Documents (no filter)"):
        if not uploaded_docs:
            st.sidebar.warning("Upload a document first.")
        else:
            with st.spinner("Chunking and indexing documents..."):
                docs = load_documents_from_uploads(uploaded_docs)
                st.session_state.vectorstore = ingest_documents_into_qdrant(
                    docs, db_client, embeddings
                )
                st.sidebar.success("Documents added to knowledge base.")

    st.sidebar.divider()

    uploaded_structured = st.sidebar.file_uploader(
        "Upload Structured Data (CSV/Excel)",
        accept_multiple_files=False,
        type=["csv", "xlsx", "xls"],
    )

    if st.sidebar.button("Process Structured Data"):
        if not uploaded_structured:
            st.sidebar.warning("Upload a CSV or Excel file first.")
        else:
            with st.spinner("Loading structured data..."):
                try:
                    msg = ingest_structured_file(uploaded_structured)
                    st.session_state.active_db = "custom_data.db"
                    st.sidebar.success(msg)
                except Exception as e:
                    st.error(f"Failed to load structured data: {e}")
