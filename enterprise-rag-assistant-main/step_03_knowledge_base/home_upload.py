"""Upload a medical document — required before asking questions."""

import streamlit as st

from step_03_knowledge_base.document_loaders import load_documents_from_uploads
from step_03_knowledge_base.vector_ingestion import ingest_documents_into_qdrant


def render_home_upload(db_client, embeddings) -> None:
    st.markdown(
        """
        ### Upload your medical document
        Add a PDF, Word file, or text note. Answers are based **only** on what you upload.
        """
    )

    uploaded = st.file_uploader(
        "Choose file (PDF, DOCX, TXT, PPTX)",
        accept_multiple_files=True,
        type=["pdf", "docx", "txt", "pptx"],
        key="home_medical_uploader",
    )

    if st.button("Upload & analyze", type="primary"):
        if not uploaded:
            st.warning("Please choose a file first.")
            return
        with st.spinner("Reading and indexing your document…"):
            docs = load_documents_from_uploads(uploaded)
            if not docs:
                st.error("Could not read this file. Try another format.")
                return
            st.session_state.vectorstore = ingest_documents_into_qdrant(
                docs, db_client, embeddings
            )
            st.session_state.docs_ready = True
            names = ", ".join(f.name for f in uploaded)
            st.success(f"Document ready: **{names}**. Ask a question below.")
