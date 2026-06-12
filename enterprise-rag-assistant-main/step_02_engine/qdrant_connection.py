"""Local Qdrant vector database client."""

import streamlit as st
from qdrant_client import QdrantClient


@st.cache_resource
def get_qdrant_client() -> QdrantClient:
    return QdrantClient(path="./qdrant_storage")
