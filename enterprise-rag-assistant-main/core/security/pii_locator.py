"""Find PII spans via semantic search then BM25 (user-selected terms only)."""

import re

import numpy as np
from rank_bm25 import BM25Okapi


def _split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    return [p.strip() for p in parts if p.strip()]


def locate_term_occurrences(
    raw_text: str,
    terms: list[str],
    embeddings_model,
    semantic_top_k: int = 5,
    bm25_top_k: int = 5,
) -> dict[str, list[str]]:
    """
    For each term: semantic sentence search, then BM25 keyword search.
    Returns term -> list of matching sentence snippets (for UI preview).
    """
    if not terms or not raw_text.strip():
        return {}

    sentences = _split_sentences(raw_text)
    if not sentences:
        return {}

    tokenized = [s.lower().split() for s in sentences]
    bm25 = BM25Okapi(tokenized)

    term_vectors = None
    if embeddings_model is not None:
        try:
            term_vectors = embeddings_model.embed_documents(terms)
            sentence_vectors = embeddings_model.embed_documents(sentences)
        except Exception:
            term_vectors = None
            sentence_vectors = None
    else:
        sentence_vectors = None

    results: dict[str, list[str]] = {}

    for idx, term in enumerate(terms):
        hits: dict[str, None] = {}

        if term_vectors is not None and sentence_vectors is not None:
            tv = np.array(term_vectors[idx])
            sv = np.array(sentence_vectors)
            norms = np.linalg.norm(sv, axis=1) * np.linalg.norm(tv)
            norms = np.where(norms == 0, 1e-9, norms)
            scores = np.dot(sv, tv) / norms
            top_idx = np.argsort(scores)[::-1][:semantic_top_k]
            for i in top_idx:
                if scores[i] > 0.35:
                    hits[sentences[i]] = None

        bm25_hits = bm25.get_top_n(term.lower().split(), sentences, n=bm25_top_k)
        for sent in bm25_hits:
            if term.lower() in sent.lower():
                hits[sent] = None

        if not hits and term.lower() in raw_text.lower():
            hits[f"[exact match in document] …{term}…"] = None

        results[term] = list(hits.keys())[:10]

    return results
