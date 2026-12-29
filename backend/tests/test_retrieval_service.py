from types import SimpleNamespace

from app.config import settings
from app.services.retrieval_service import RetrievalService


def test_retrieve_returns_relevant_chunks(monkeypatch):
    # Arrange: Mock embedding model
    class FakeEmbeddingModel:
        def embed_query(self, question):
            assert question == "What is the leave policy?"
            return [0.1, 0.2, 0.3]

    # Arrange: Mock vector store
    class FakeVectorStore:
        def search(
            self,
            session_id,
            vector,
            top_k,
            document_ids=None,
        ):
            assert session_id == "session-123"
            assert vector == [0.1, 0.2, 0.3]
            assert top_k == 8
            assert document_ids is None

            return [
                SimpleNamespace(
                    score=0.85,
                    payload={
                        "document_id": "doc-123",
                        "document_name": "HR_Policy.pdf",
                        "chunk_index": 2,
                        "page_number": 3,
                        "section": "Leave Policy",
                        "content": "Employees receive 20 days of annual leave.",
                    },
                )
            ]

    service = RetrievalService(
        vector_store=FakeVectorStore(),
        embedding_model=FakeEmbeddingModel(),
    )

    # Act
    results = service.retrieve(
        session_id="session-123",
        question="What is the leave policy?",
    )

    # Assert
    assert len(results) == 1
    assert results[0]["document_id"] == "doc-123"
    assert results[0]["document_name"] == "HR_Policy.pdf"
    assert results[0]["page_number"] == 3
    assert results[0]["section"] == "Leave Policy"
    assert results[0]["score"] == 0.85


def test_retrieve_filters_low_similarity_chunks():
    class FakeEmbeddingModel:
        def embed_query(self, question):
            return [0.1, 0.2, 0.3]

    class FakeVectorStore:
        def search(self, session_id, vector, top_k, document_ids=None):
            return [
                SimpleNamespace(
                    score=0.85,
                    payload={"content": "Relevant information"},
                ),
                SimpleNamespace(
                    score=0.20,
                    payload={"content": "Irrelevant information"},
                ),
            ]

    service = RetrievalService(
        vector_store=FakeVectorStore(),
        embedding_model=FakeEmbeddingModel(),
    )

    results = service.retrieve(
        session_id="session-123",
        question="What is the policy?",
    )

    assert len(results) == 1
    assert results[0]["content"] == "Relevant information"
    assert results[0]["score"] == 0.85


def test_retrieve_returns_empty_list_when_no_results():
    class FakeEmbeddingModel:
        def embed_query(self, question):
            return [0.1, 0.2, 0.3]

    class FakeVectorStore:
        def search(self, session_id, vector, top_k, document_ids=None):
            return []

    service = RetrievalService(
        vector_store=FakeVectorStore(),
        embedding_model=FakeEmbeddingModel(),
    )

    results = service.retrieve(
        session_id="session-123",
        question="What is the company policy?",
    )

    assert results == []


def test_retrieve_passes_selected_document_ids():
    selected_ids = ["doc-101", "doc-102"]

    class FakeEmbeddingModel:
        def embed_query(self, question):
            return [0.1, 0.2, 0.3]

    class FakeVectorStore:
        def search(self, session_id, vector, top_k, document_ids=None):
            assert document_ids == selected_ids
            return []

    service = RetrievalService(
        vector_store=FakeVectorStore(),
        embedding_model=FakeEmbeddingModel(),
    )

    results = service.retrieve(
        session_id="session-123",
        question="Compare these documents",
        document_ids=selected_ids,
    )

    assert results == []


def test_retrieve_accepts_chunk_at_similarity_threshold(monkeypatch):
    monkeypatch.setattr(settings, "SCORE_THRESHOLD", 0.30)

    class FakeEmbeddingModel:
        def embed_query(self, question):
            return [0.1, 0.2, 0.3]

    class FakeVectorStore:
        def search(self, session_id, vector, top_k, document_ids=None):
            return [
                SimpleNamespace(
                    score=0.30,
                    payload={"content": "Threshold boundary information"},
                )
            ]

    service = RetrievalService(
        vector_store=FakeVectorStore(),
        embedding_model=FakeEmbeddingModel(),
    )

    results = service.retrieve(
        session_id="session-123",
        question="What is the policy?",
    )

    assert len(results) == 1
    assert results[0]["content"] == "Threshold boundary information"