"""Pickle cache of document chunks for BM25 sparse search."""

import os
import pickle


CACHE_PATH = "local_docs.pkl"


def save_local_documents(chunks) -> None:
    with open(CACHE_PATH, "wb") as f:
        pickle.dump(chunks, f)


def load_local_documents() -> list:
    if os.path.exists(CACHE_PATH):
        with open(CACHE_PATH, "rb") as f:
            return pickle.load(f)
    return []


def clear_local_documents_cache() -> None:
    if os.path.exists(CACHE_PATH):
        os.remove(CACHE_PATH)
