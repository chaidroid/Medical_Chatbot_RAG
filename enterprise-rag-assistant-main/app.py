"""
Medical Assist AI — upload a document, ask a question, get an answer from that document.
API key is read from .env on the server (never shown in the UI).
"""

import streamlit as st

from step_01_authentication import configure_langsmith_from_env, load_groq_api_key
from step_02_engine import bootstrap_engine, ensure_vectorstores
from step_03_knowledge_base.home_upload import render_home_upload
from step_06_query import render_query_panel

st.set_page_config(
    page_title="Medical Assist AI",
    page_icon="🏥",
    layout="centered",
)

configure_langsmith_from_env()

st.markdown(
    """
    # 🏥 Medical Assist AI
    Upload a medical document and ask questions. Every answer comes from **your file only**.
    """
)

groq_api_key = load_groq_api_key()
if not groq_api_key:
    st.error("The assistant is not available right now. Please try again later.")
    st.stop()

try:
    embeddings, llm, _groq_client, db_client = bootstrap_engine(groq_api_key)
except Exception:
    st.error("The assistant could not start. Please try again later.")
    st.stop()

ensure_vectorstores(db_client, embeddings)

render_home_upload(db_client, embeddings)
render_query_panel(llm)
