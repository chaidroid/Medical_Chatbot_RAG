"""Secure ingest UI: scan → user picks crops → redact → chunk."""

import streamlit as st
from langchain_core.documents import Document

from core.security.document_scanner import scan_document_for_pii
from core.security.pii_locator import locate_term_occurrences
from core.security.pii_redactor import redact_text
from step_03_knowledge_base.document_loaders import load_documents_from_uploads
from step_03_knowledge_base.vector_ingestion import ingest_documents_into_qdrant


def _docs_to_raw_text(docs: list) -> str:
    return "\n\n".join(d.page_content for d in docs if d.page_content)


def _init_scan_state():
    defaults = {
        "secure_raw_text": None,
        "secure_scan": None,
        "secure_source_name": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def render_secure_document_filter(db_client, embeddings, groq_client) -> None:
    """Step 3a: PII scan and manual crop before Qdrant ingest."""
    _init_scan_state()
    st.sidebar.subheader("Secure filter (before chunking)")

    uploaded_docs = st.sidebar.file_uploader(
        "Upload Documents (PDF, DOCX, TXT, PPTX)",
        accept_multiple_files=True,
        type=["pdf", "docx", "txt", "pptx"],
        key="secure_doc_uploader",
    )

    if st.sidebar.button("1. Scan for PII"):
        if not uploaded_docs:
            st.sidebar.warning("Upload a document first.")
        else:
            with st.spinner("Loading and scanning..."):
                docs = load_documents_from_uploads(uploaded_docs)
                if not docs:
                    st.sidebar.error("Could not load documents.")
                else:
                    raw = _docs_to_raw_text(docs)
                    scan = scan_document_for_pii(raw, groq_client)
                    st.session_state.secure_raw_text = raw
                    st.session_state.secure_scan = scan
                    st.session_state.secure_source_name = ", ".join(
                        f.name for f in uploaded_docs
                    )
                    if not scan["safe"]:
                        st.sidebar.error(f"Blocked: {scan['reason']}")
                    else:
                        st.sidebar.success(scan["reason"] or "Document safe to review.")

    scan = st.session_state.secure_scan
    raw_text = st.session_state.secure_raw_text

    if not scan or not raw_text or not scan.get("safe"):
        return

    st.sidebar.caption("Check items **you** want cropped (AI only lists candidates).")

    selected_names = _checkbox_group("Names", scan.get("names", []), "pii_name")
    selected_phones = _checkbox_group("Phones", scan.get("phones", []), "pii_phone")
    selected_addresses = _checkbox_group(
        "Addresses", scan.get("addresses", []), "pii_addr"
    )

    custom = st.sidebar.text_area(
        "Extra words to crop (one per line)",
        key="pii_custom_terms",
        height=80,
    )
    custom_terms = [ln.strip() for ln in custom.splitlines() if ln.strip()]

    all_terms = selected_names + selected_phones + selected_addresses + custom_terms
    if all_terms and st.sidebar.button("Preview locations"):
        with st.spinner("Semantic + BM25 locate..."):
            locs = locate_term_occurrences(raw_text, all_terms, embeddings)
            st.session_state.pii_locations = locs

    if "pii_locations" in st.session_state and st.session_state.pii_locations:
        with st.sidebar.expander("Match preview"):
            for term, snippets in st.session_state.pii_locations.items():
                st.markdown(f"**{term}** ({len(snippets)} hits)")
                for snip in snippets[:3]:
                    st.caption(snip[:200])

    if st.sidebar.button("2. Crop & ingest"):
        if not all_terms:
            st.sidebar.warning("Select or type at least one item to crop.")
        else:
            redacted = redact_text(
                raw_text,
                names=selected_names,
                phones=selected_phones,
                addresses=selected_addresses,
                extra=custom_terms,
            )
            doc = Document(
                page_content=redacted,
                metadata={"source": st.session_state.secure_source_name or "redacted"},
            )
            with st.spinner("Chunking and indexing..."):
                st.session_state.vectorstore = ingest_documents_into_qdrant(
                    [doc], db_client, embeddings
                )
            st.sidebar.success("Redacted text ingested.")
            with st.sidebar.expander("Redacted preview"):
                st.text(redacted[:1500] + ("…" if len(redacted) > 1500 else ""))
            _clear_scan_state()


def _checkbox_group(label: str, items: list[str], prefix: str) -> list[str]:
    selected = []
    if not items:
        st.sidebar.caption(f"No {label.lower()} candidates found.")
        return selected
    st.sidebar.markdown(f"**{label}**")
    for i, item in enumerate(items):
        if st.sidebar.checkbox(item, key=f"{prefix}_{i}"):
            selected.append(item)
    return selected


def _clear_scan_state() -> None:
    for key in ("secure_raw_text", "secure_scan", "secure_source_name", "pii_locations"):
        if key in st.session_state:
            del st.session_state[key]
