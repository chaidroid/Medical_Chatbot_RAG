"""Remove all vector collections and local BM25 cache."""

from step_03_knowledge_base.local_docs_cache import clear_local_documents_cache


def wipe_knowledge_base(db_client) -> None:
    if db_client.collection_exists(collection_name="my_documents"):
        db_client.delete_collection(collection_name="my_documents")
    if db_client.collection_exists(collection_name="past_queries"):
        db_client.delete_collection(collection_name="past_queries")
    clear_local_documents_cache()
