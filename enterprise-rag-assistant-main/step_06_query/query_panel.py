"""Ask questions — answers come only from uploaded documents."""

import streamlit as st

from step_03_knowledge_base.local_docs_cache import load_local_documents
from core.pipeline.document_qa import answer_from_documents
from step_06_query.live_feed import (
    init_feed_state,
    make_event_handler,
    render_status_panel,
    reset_feed,
)


def render_query_panel(llm) -> None:
    init_feed_state()

    if not st.session_state.get("vectorstore"):
        return

    st.markdown("---")
    st.markdown("### Ask about your document")

    query = st.text_input(
        "Your question",
        placeholder="e.g. What is the patient's diagnosis? What medications are listed?",
        label_visibility="collapsed",
    )

    if not query:
        return

    local_docs = load_local_documents()
    if not local_docs:
        st.error("Document index missing. Please upload and process your file again.")
        return

    status_slot = st.empty()
    reset_feed()
    on_event = make_event_handler(status_slot)

    try:
        with st.spinner("Reading your document…"):
            answer, latency, contexts, tokens = answer_from_documents(
                query=query,
                vectorstore=st.session_state.vectorstore,
                local_docs=local_docs,
                llm=llm,
                on_event=on_event,
            )

        with status_slot.container():
            render_status_panel()

        st.markdown(f"**Answer:** {answer}")

        with st.expander("Sections used from your document"):
            for i, ctx in enumerate(contexts, 1):
                st.markdown(f"**{i}.**\n```\n{ctx[:1500]}\n```")

    except Exception as e:
        st.error(f"Something went wrong: {e}")
