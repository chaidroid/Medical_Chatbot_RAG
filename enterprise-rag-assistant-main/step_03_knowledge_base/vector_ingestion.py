"""Chunk documents and store embeddings in Qdrant."""

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_qdrant import QdrantVectorStore
from qdrant_client.models import Distance, VectorParams

from step_03_knowledge_base.local_docs_cache import save_local_documents


def ingest_documents_into_qdrant(docs, db_client, embeddings):
    splits = RecursiveCharacterTextSplitter(
        chunk_size=600, chunk_overlap=50
    ).split_documents(docs)

    save_local_documents(splits)

    if not db_client.collection_exists(collection_name="my_documents"):
        db_client.create_collection(
            collection_name="my_documents",
            vectors_config=VectorParams(size=384, distance=Distance.COSINE),
        )

    vector_store = QdrantVectorStore(
        client=db_client,
        collection_name="my_documents",
        embedding=embeddings,
    )
    vector_store.add_documents(splits)
    return vector_store
