from app.config import settings


class RetrievalService:
    def __init__(
        self,
        vector_store,
        embedding_model,
    ):
        self.vector_store = vector_store
        self.embedding_model = embedding_model


    def retrieve(
        self,
        session_id: str,
        question: str,
        document_ids: list[str] | None = None,
    ):
        # Step 1: Convert the user's question into an embedding
        query_vector = self.embedding_model.embed_query(question)

        # Step 2: Search Qdrant for relevant document chunks
        results = self.vector_store.search(
            session_id=session_id,
            vector=query_vector,
            top_k=settings.TOP_K,
            document_ids=document_ids,
        )

        # Step 3: Filter results using the similarity threshold
        relevant_chunks = []

        for result in results:
            if result.score < settings.SCORE_THRESHOLD:
                continue

            payload = result.payload or {}

            relevant_chunks.append({
                "document_id": payload.get("document_id"),
                "document_name": payload.get("document_name"),
                "chunk_index": payload.get("chunk_index"),
                "page_number": payload.get("page_number"),
                "section": payload.get("section"),
                "content": payload.get("content"),
                "score": result.score,
            })

        return relevant_chunks