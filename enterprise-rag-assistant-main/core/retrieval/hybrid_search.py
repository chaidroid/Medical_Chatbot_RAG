"""Dense (Qdrant) + sparse (BM25) retrieval with FlashRank reranking."""

import time

from rank_bm25 import BM25Okapi
from flashrank import Ranker, RerankRequest


def retrieve_documents(query, vectorstore, local_docs):
    start_time = time.time()

    dense_docs = vectorstore.similarity_search(query, k=5)

    tokenized_corpus = [doc.page_content.lower().split() for doc in local_docs]
    bm25 = BM25Okapi(tokenized_corpus)
    sparse_docs = bm25.get_top_n(query.lower().split(), local_docs, n=5)

    unique_docs = {}
    for doc in dense_docs + sparse_docs:
        unique_docs[doc.page_content] = doc
    all_docs = list(unique_docs.values())

    ranker = Ranker()
    passages = [
        {"id": i, "text": doc.page_content, "meta": doc.metadata}
        for i, doc in enumerate(all_docs)
    ]
    reranked = ranker.rerank(RerankRequest(query=query, passages=passages))[:3]

    return reranked, time.time() - start_time
