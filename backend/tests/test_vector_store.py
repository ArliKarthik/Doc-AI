import numpy as np
import pytest
from qdrant_client import QdrantClient

from app.config import settings
from app.stores.vector_store import VectorStore


@pytest.fixture
def vector_store(monkeypatch):
    monkeypatch.setattr(settings, "QDRANT_MODE", "embedded")

    client = QdrantClient(":memory:")
    monkeypatch.setattr(
        "app.stores.vector_store.QdrantClient",
        lambda **kwargs: client
    )

    store = VectorStore()
    store.ensure_collection()

    yield store

    client.close()


def create_chunks(document_name):
    return [
        {
            "document_name": document_name,
            "chunk_index": 0,
            "page_number": 1,
            "section": None,
            "content": f"Content from {document_name}",
        }
    ]


def create_vector():
    return np.array([1.0] + [0.0] * 383)


def test_search_all_documents_in_session(vector_store):
    vector = create_vector()

    vector_store.upsert(
        "session-1", "doc-1", create_chunks("report.pdf"), [vector]
    )
    vector_store.upsert(
        "session-1", "doc-2", create_chunks("invoice.pdf"), [vector]
    )

    results = vector_store.search("session-1", vector, 10)

    assert len(results) == 2


def test_search_selected_documents(vector_store):
    vector = create_vector()

    vector_store.upsert(
        "session-1", "doc-1", create_chunks("report.pdf"), [vector]
    )
    vector_store.upsert(
        "session-1", "doc-2", create_chunks("invoice.pdf"), [vector]
    )

    results = vector_store.search(
        "session-1", vector, 10, document_ids=["doc-2"]
    )

    assert len(results) == 1
    assert results[0].payload["document_id"] == "doc-2"


def test_search_empty_document_selection(vector_store):
    vector = create_vector()

    vector_store.upsert(
        "session-1", "doc-1", create_chunks("report.pdf"), [vector]
    )

    results = vector_store.search(
        "session-1", vector, 10, document_ids=[]
    )

    assert results == []


def test_search_does_not_return_other_sessions(vector_store):
    vector = create_vector()

    vector_store.upsert(
        "session-1", "doc-1", create_chunks("report.pdf"), [vector]
    )
    vector_store.upsert(
        "session-2", "doc-2", create_chunks("invoice.pdf"), [vector]
    )

    results = vector_store.search("session-1", vector, 10)

    assert len(results) == 1
    assert results[0].payload["session_id"] == "session-1"


def test_delete_document_only_from_its_session(vector_store):
    vector = create_vector()

    vector_store.upsert(
        "session-1", "doc-1", create_chunks("report.pdf"), [vector]
    )
    vector_store.upsert(
        "session-2", "doc-1", create_chunks("invoice.pdf"), [vector]
    )

    vector_store.delete_document("session-1", "doc-1")

    session_1_results = vector_store.search(
        "session-1", vector, 10
    )
    session_2_results = vector_store.search(
        "session-2", vector, 10
    )

    assert session_1_results == []
    assert len(session_2_results) == 1
