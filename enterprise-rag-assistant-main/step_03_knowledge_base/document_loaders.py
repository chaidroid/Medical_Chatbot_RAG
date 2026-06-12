"""Load PDF, TXT, DOCX, and PPTX into LangChain documents."""

import os
import tempfile

import streamlit as st
from langchain_community.document_loaders import (
    PyPDFLoader,
    TextLoader,
    Docx2txtLoader,
    UnstructuredPowerPointLoader,
)

def _create_loader(ext: str, path: str):
    if ext == ".pdf":
        return PyPDFLoader(path)
    if ext == ".txt":
        return TextLoader(path, encoding="utf-8")
    if ext == ".docx":
        return Docx2txtLoader(path)
    if ext == ".pptx":
        return UnstructuredPowerPointLoader(path)
    return None


def load_documents_from_uploads(uploaded_files) -> list:
    docs = []
    for uploaded_file in uploaded_files:
        ext = os.path.splitext(uploaded_file.name)[1].lower()
        with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
            tmp.write(uploaded_file.getvalue())
            tmp_path = tmp.name

        loader = _create_loader(ext, tmp_path)
        if not loader:
            st.warning(f"Unsupported file type: {ext}")
            os.unlink(tmp_path)
            continue

        try:
            docs.extend(loader.load())
        except Exception as e:
            st.error(f"Error loading {uploaded_file.name}: {e}")
        finally:
            os.unlink(tmp_path)

    return docs
