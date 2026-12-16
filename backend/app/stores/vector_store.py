from uuid import uuid4

from qdrant_client import QdrantClient, models

from app.config import settings


class VectorStore:

    def __init__(self):
        if settings.QDRANT_MODE == "embedded":
            self.client = QdrantClient(path="./qdrant_data")
        else:
            self.client = QdrantClient(url=settings.QDRANT_URL)

        self.collection_name = "chunks"

    def ensure_collection(self):
        if not self.client.collection_exists(self.collection_name):
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=models.VectorParams(
                    size=384,
                    distance=models.Distance.COSINE
                )
            )

        self.client.create_payload_index(
            collection_name=self.collection_name,
            field_name="session_id",
            field_schema=models.PayloadSchemaType.KEYWORD
        )

        self.client.create_payload_index(
            collection_name=self.collection_name,
            field_name="document_id",
            field_schema=models.PayloadSchemaType.KEYWORD
        )

    def upsert(self, session_id, document_id, chunks, vectors):
        points = []

        for chunk, vector in zip(chunks, vectors):
            points.append(
                models.PointStruct(
                    id=str(uuid4()),
                    vector=vector.tolist(),
                    payload={
                        "session_id": session_id,
                        "document_id": document_id,
                        "document_name": chunk["document_name"],
                        "chunk_index": chunk["chunk_index"],
                        "page_number": chunk["page_number"],
                        "section": chunk["section"],
                        "content": chunk["content"],
                    },
                )
            )

        self.client.upsert(
            collection_name=self.collection_name,
            points=points
        )

    def search(self, session_id, vector, top_k):
        results = self.client.query_points(
            collection_name=self.collection_name,
            query=vector.tolist(),
            query_filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="session_id",
                        match=models.MatchValue(value=session_id)
                    )
                ]
            ),
            limit=top_k,
            with_payload=True
        )

        return results.points

    def delete_document(self, document_id):
        self.client.delete(
            collection_name=self.collection_name,
            points_selector=models.FilterSelector(
                filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="document_id",
                            match=models.MatchValue(value=document_id)
                        )
                    ]
                )
            )
        )

    def delete_session(self, session_id):
        self.client.delete(
            collection_name=self.collection_name,
            points_selector=models.FilterSelector(
                filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="session_id",
                            match=models.MatchValue(value=session_id)
                        )
                    ]
                )
            )
        )