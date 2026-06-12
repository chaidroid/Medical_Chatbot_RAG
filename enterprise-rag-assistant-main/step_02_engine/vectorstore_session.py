"""Load or create Qdrant LangChain vectorstores in Streamlit session."""

import streamlit as st
from langchain_qdrant import QdrantVectorStore
from qdrant_client.models import VectorParams, Distance


def ensure_document_vectorstore(db_client, embeddings):
    if "vectorstore" in st.session_state:
        return

    if db_client.collection_exists(collection_name="my_documents"):
        st.session_state.vectorstore = QdrantVectorStore(
            client=db_client,
            collection_name="my_documents",
            embedding=embeddings,
        )
        st.sidebar.success("Loaded existing document database from disk.")
    else:
        st.sidebar.info("No document database yet. Upload files in step 3.")


def ensure_query_memory_vectorstore(db_client, embeddings):
    if "query_vectorstore" in st.session_state:
        return

    if not db_client.collection_exists(collection_name="past_queries"):
        db_client.create_collection(
            collection_name="past_queries",
            vectors_config=VectorParams(size=384, distance=Distance.COSINE),
        )

    st.session_state.query_vectorstore = QdrantVectorStore(
        client=db_client,
        collection_name="past_queries",
        embedding=embeddings,
    )
