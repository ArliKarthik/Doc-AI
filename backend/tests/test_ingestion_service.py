
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.config import settings
from app.services.ingestion_service import IngestionService


def test_validate_upload_rejects_when_document_limit_reached():
    # Arrange: create the ingestion service
    service = IngestionService(
        file_store=None,
        vector_store=None,
        embedding_model=None,
    )

    # Create a session that already has 10 documents
    session = SimpleNamespace(
        documents=[
            object()
            for _ in range(settings.MAX_DOCS_PER_SESSION)
        ]
    )

    # Act and Assert: uploading another document should fail
    with pytest.raises(HTTPException) as exc_info:
        service.validate_upload(
            session,
            "new_document.txt",
            b"Sample document content",
        )

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == (
        "Maximum 10 documents allowed per session."
    )



def test_validate_upload_accepts_valid_txt_file():
    service = IngestionService(
        file_store=None,
        vector_store=None,
        embedding_model=None,
    )

    session = SimpleNamespace(documents=[])

    filename = "sample.txt"
    content = b"This is a valid text document."

    # Should not raise any exception
    service.validate_upload(session, filename, content)



def test_validate_upload_rejects_unsupported_extension():
    service = IngestionService(
        file_store=None,
        vector_store=None,
        embedding_model=None,
    )

    session = SimpleNamespace(documents=[])

    with pytest.raises(HTTPException) as exc_info:
        service.validate_upload(
            session,
            "malicious.exe",
            b"Sample content",
        )

    assert exc_info.value.status_code == 415



def test_validate_upload_rejects_oversized_file():
    service = IngestionService(
        file_store=None,
        vector_store=None,
        embedding_model=None,
    )

    session = SimpleNamespace(documents=[])

    # Create content slightly larger than the configured limit
    content = b"a" * (settings.MAX_FILE_MB * 1024 * 1024 + 1)

    with pytest.raises(HTTPException) as exc_info:
        service.validate_upload(
            session,
            "large.txt",
            content,
        )

    assert exc_info.value.status_code == 413



def test_validate_upload_rejects_mismatched_file_content():
    service = IngestionService(
        file_store=None,
        vector_store=None,
        embedding_model=None,
    )

    session = SimpleNamespace(documents=[])

    # Filename says PDF, but content is plain text
    content = b"This is not a valid PDF document."

    with pytest.raises(HTTPException) as exc_info:
        service.validate_upload(
            session,
            "report.pdf",
            content,
        )

    assert exc_info.value.status_code == 415



def test_extract_document_text_for_txt_file(monkeypatch):
    service = IngestionService(
        file_store=None,
        vector_store=None,
        embedding_model=None,
    )

    # Mock the file store
    class FakeFileStore:
        def save_original(self, session_id, document_id, filename, content):
            return "fake-file-path"

        def save_text(self, session_id, document_id, text):
            self.saved_text = text

    fake_file_store = FakeFileStore()
    service.file_store = fake_file_store

    # Mock TXT extraction
    def fake_extract_txt(file_path):
        return [
            {
                "page_number": None,
                "section": None,
                "text": "Hello    world",
            }
        ]

    monkeypatch.setattr(
        "app.services.ingestion_service.extract_txt",
        fake_extract_txt,
    )

    # Execute extraction
    result = service.extract_document_text(
        session_id="session-123",
        document_id="document-123",
        filename="sample.txt",
        content=b"Hello world",
    )

    # Verify the extracted and cleaned content
    assert result[0]["text"] == "Hello world"
    assert fake_file_store.saved_text == result



def test_extract_document_text_for_pdf_file(monkeypatch):
    service = IngestionService(
        file_store=None,
        vector_store=None,
        embedding_model=None,
    )

    class FakeFileStore:
        def save_original(self, session_id, document_id, filename, content):
            return "fake-pdf-path"

        def save_text(self, session_id, document_id, text):
            self.saved_text = text

    fake_file_store = FakeFileStore()
    service.file_store = fake_file_store

    def fake_extract_pdf(file_path):
        return [
            {
                "page_number": 1,
                "section": None,
                "text": "First    page content",
            },
            {
                "page_number": 2,
                "section": None,
                "text": "Second    page content",
            },
        ]

    monkeypatch.setattr(
        "app.services.ingestion_service.extract_pdf",
        fake_extract_pdf,
    )

    result = service.extract_document_text(
        session_id="session-123",
        document_id="document-456",
        filename="report.pdf",
        content=b"%PDF-fake-content",
    )

    assert len(result) == 2
    assert result[0]["text"] == "First page content"
    assert result[1]["text"] == "Second page content"
    assert fake_file_store.saved_text == result



def test_extract_document_text_rejects_pdf_exceeding_page_limit(
    monkeypatch,
):
    service = IngestionService(
        file_store=None,
        vector_store=None,
        embedding_model=None,
    )

    class FakeFileStore:
        def save_original(self, session_id, document_id, filename, content):
            return "fake-pdf-path"

        def save_text(self, session_id, document_id, text):
            pytest.fail("Text should not be saved for an oversized PDF")

    service.file_store = FakeFileStore()

    def fake_extract_pdf(file_path):
        return [
            {
                "page_number": page,
                "section": None,
                "text": f"Page {page} content",
            }
            for page in range(1, settings.MAX_PAGES + 2)
        ]

    monkeypatch.setattr(
        "app.services.ingestion_service.extract_pdf",
        fake_extract_pdf,
    )

    with pytest.raises(HTTPException) as exc_info:
        service.extract_document_text(
            session_id="session-123",
            document_id="document-789",
            filename="large_report.pdf",
            content=b"%PDF-fake-content",
        )

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == (
        "PDF exceeds the maximum page limit."
    )



def test_extract_document_text_for_docx_file(monkeypatch):
    service = IngestionService(
        file_store=None,
        vector_store=None,
        embedding_model=None,
    )

    class FakeFileStore:
        def save_original(self, session_id, document_id, filename, content):
            return "fake-docx-path"

        def save_text(self, session_id, document_id, text):
            self.saved_text = text

    fake_file_store = FakeFileStore()
    service.file_store = fake_file_store

    def fake_extract_docx(file_path):
        return [
            {
                "page_number": None,
                "section": "Introduction",
                "text": "This    is an introduction.",
            },
            {
                "page_number": None,
                "section": "Conclusion",
                "text": "This    is the conclusion.",
            },
        ]

    monkeypatch.setattr(
        "app.services.ingestion_service.extract_docx",
        fake_extract_docx,
    )

    result = service.extract_document_text(
        session_id="session-123",
        document_id="document-docx",
        filename="report.docx",
        content=b"fake-docx-content",
    )

    assert len(result) == 2
    assert result[0]["section"] == "Introduction"
    assert result[0]["text"] == "This is an introduction."
    assert result[1]["section"] == "Conclusion"
    assert result[1]["text"] == "This is the conclusion."
    assert fake_file_store.saved_text == result



def test_create_chunks_and_embeddings_for_txt_file(monkeypatch):
    service = IngestionService(
        file_store=None,
        vector_store=None,
        embedding_model=None,
    )

    # Mock the chunker
    def fake_chunk_txt(extracted_data):
        return [
            {
                "chunk_index": 0,
                "page_number": None,
                "section": "Part 1",
                "content": "This is the first document chunk.",
            },
            {
                "chunk_index": 1,
                "page_number": None,
                "section": "Part 2",
                "content": "This is the second document chunk.",
            },
        ]

    monkeypatch.setattr(
        service.chunker,
        "chunk_txt",
        fake_chunk_txt,
    )

    # Mock the embedding model
    class FakeEmbeddingModel:
        def embed_documents(self, texts):
            return [
                [0.1, 0.2, 0.3],
                [0.4, 0.5, 0.6],
            ]

    service.embedding_model = FakeEmbeddingModel()

    extracted_data = [
        {
            "page_number": None,
            "section": None,
            "text": "Sample extracted document content.",
        }
    ]

    chunks, vectors = service.create_chunks_and_embeddings(
        "sample.txt",
        extracted_data,
    )

    assert len(chunks) == 2
    assert len(vectors) == 2
    assert chunks[0]["document_name"] == "sample.txt"
    assert chunks[1]["document_name"] == "sample.txt"
    assert chunks[0]["content"] == "This is the first document chunk."



def test_create_chunks_and_embeddings_rejects_empty_chunks(
    monkeypatch,
):
    service = IngestionService(
        file_store=None,
        vector_store=None,
        embedding_model=None,
    )

    # Mock chunker to return no meaningful chunks
    def fake_chunk_txt(extracted_data):
        return []

    monkeypatch.setattr(
        service.chunker,
        "chunk_txt",
        fake_chunk_txt,
    )

    # Embedding should never be called
    class FakeEmbeddingModel:
        def embed_documents(self, texts):
            pytest.fail("Embedding should not run for empty chunks")

    service.embedding_model = FakeEmbeddingModel()

    extracted_data = [
        {
            "page_number": None,
            "section": None,
            "text": "",
        }
    ]

    with pytest.raises(HTTPException) as exc_info:
        service.create_chunks_and_embeddings(
            "empty.txt",
            extracted_data,
        )

    assert exc_info.value.status_code == 422
    assert exc_info.value.detail == (
        "No meaningful text found in the document."
    )



def test_store_document_vectors_successfully():
    service = IngestionService(
        file_store=None,
        vector_store=None,
        embedding_model=None,
    )

    class FakeVectorStore:
        def upsert(self, **kwargs):
            self.received_data = kwargs

    fake_vector_store = FakeVectorStore()
    service.vector_store = fake_vector_store

    chunks = [
        {
            "chunk_index": 0,
            "document_name": "sample.txt",
            "page_number": None,
            "section": "Part 1",
            "content": "First chunk content.",
        },
        {
            "chunk_index": 1,
            "document_name": "sample.txt",
            "page_number": None,
            "section": "Part 2",
            "content": "Second chunk content.",
        },
    ]

    vectors = [
        [0.1, 0.2, 0.3],
        [0.4, 0.5, 0.6],
    ]

    service.store_document_vectors(
        session_id="session-123",
        document_id="document-123",
        chunks=chunks,
        vectors=vectors,
    )

    assert fake_vector_store.received_data["session_id"] == "session-123"
    assert fake_vector_store.received_data["document_id"] == "document-123"
    assert fake_vector_store.received_data["chunks"] == chunks
    assert fake_vector_store.received_data["vectors"] == vectors



def test_store_document_vectors_rejects_mismatched_counts():
    service = IngestionService(
        file_store=None,
        vector_store=None,
        embedding_model=None,
    )

    class FakeVectorStore:
        def upsert(self, **kwargs):
            pytest.fail("Vector storage should not be called")

    service.vector_store = FakeVectorStore()

    chunks = [
        {"content": "First chunk"},
        {"content": "Second chunk"},
        {"content": "Third chunk"},
    ]

    vectors = [
        [0.1, 0.2, 0.3],
        [0.4, 0.5, 0.6],
    ]

    with pytest.raises(ValueError) as exc_info:
        service.store_document_vectors(
            session_id="session-123",
            document_id="document-123",
            chunks=chunks,
            vectors=vectors,
        )

    assert str(exc_info.value) == (
        "Number of chunks and embeddings must match."
    )



def test_ingest_document_successfully(monkeypatch):
    service = IngestionService(
        file_store=None,
        vector_store=None,
        embedding_model=None,
    )

    session = SimpleNamespace(
        id="session-123",
        documents=[],
    )

    # Mock validation
    monkeypatch.setattr(
        service,
        "validate_upload",
        lambda session, filename, content: None,
    )

    # Mock extraction
    monkeypatch.setattr(
        service,
        "extract_document_text",
        lambda session_id, document_id, filename, content: [
            {
                "page_number": None,
                "section": None,
                "text": "Sample document content.",
            }
        ],
    )

    # Mock chunking and embeddings
    chunks = [
        {
            "chunk_index": 0,
            "document_name": "sample.txt",
            "page_number": None,
            "section": "Part 1",
            "content": "Sample document content.",
        }
    ]

    vectors = [[0.1, 0.2, 0.3]]

    monkeypatch.setattr(
        service,
        "create_chunks_and_embeddings",
        lambda filename, extracted_data: (chunks, vectors),
    )

    # Mock vector storage
    stored_data = {}

    def fake_store_document_vectors(
        session_id,
        document_id,
        chunks,
        vectors,
    ):
        stored_data["session_id"] = session_id
        stored_data["document_id"] = document_id
        stored_data["chunks"] = chunks
        stored_data["vectors"] = vectors

    monkeypatch.setattr(
        service,
        "store_document_vectors",
        fake_store_document_vectors,
    )

    # Execute complete ingestion workflow
    document = service.ingest_document(
        session=session,
        filename="sample.txt",
        content=b"Sample document content.",
    )

    # Verify successful ingestion
    assert document.filename == "sample.txt"
    assert document.file_type == ".txt"
    assert document.status == "completed"

    # Verify document was added to session
    assert len(session.documents) == 1
    assert session.documents[0].id == document.id

    # Verify vectors were stored for the correct session/document
    assert stored_data["session_id"] == session.id
    assert stored_data["document_id"] == document.id
    assert stored_data["chunks"] == chunks
    assert stored_data["vectors"] == vectors



def test_ingest_document_cleans_up_when_vector_storage_fails(
    monkeypatch,
):
    class FakeFileStore:
        def __init__(self):
            self.deleted_documents = []

        def delete_document(self, session_id, document_id):
            self.deleted_documents.append((session_id, document_id))

    class FakeVectorStore:
        def __init__(self):
            self.deleted_documents = []

        def delete_document(self, session_id, document_id):
            self.deleted_documents.append((session_id, document_id))

    fake_file_store = FakeFileStore()
    fake_vector_store = FakeVectorStore()

    service = IngestionService(
        file_store=fake_file_store,
        vector_store=fake_vector_store,
        embedding_model=None,
    )

    session = SimpleNamespace(
        id="session-123",
        documents=[],
    )

    # Mock validation and extraction
    monkeypatch.setattr(
        service,
        "validate_upload",
        lambda session, filename, content: None,
    )

    monkeypatch.setattr(
        service,
        "extract_document_text",
        lambda session_id, document_id, filename, content: [],
    )

    # Mock chunk generation
    monkeypatch.setattr(
        service,
        "create_chunks_and_embeddings",
        lambda filename, extracted_data: (
            [{"content": "Sample chunk"}],
            [[0.1, 0.2, 0.3]],
        ),
    )

    # Simulate vector storage failure
    def failing_store(*args, **kwargs):
        raise RuntimeError("Qdrant storage failed")

    monkeypatch.setattr(
        service,
        "store_document_vectors",
        failing_store,
    )

    with pytest.raises(
        RuntimeError,
        match="Qdrant storage failed",
    ):
        service.ingest_document(
            session=session,
            filename="sample.txt",
            content=b"Sample content",
        )

    # Verify both cleanup operations
    document_id = (
        fake_file_store.deleted_documents[0][1]
    )

    assert fake_file_store.deleted_documents == [
        ("session-123", document_id)
    ]

    assert fake_vector_store.deleted_documents == [
        ("session-123", document_id)
    ]

    # Failed document should be removed from session
    assert session.documents == []


def test_ingest_document_cleans_up_when_extraction_fails(
    monkeypatch,
):
    class FakeFileStore:
        def __init__(self):
            self.deleted_documents = []

        def delete_document(self, session_id, document_id):
            self.deleted_documents.append((session_id, document_id))

    class FakeVectorStore:
        def __init__(self):
            self.deleted_documents = []

        def delete_document(self, session_id, document_id):
            self.deleted_documents.append((session_id, document_id))

    fake_file_store = FakeFileStore()
    fake_vector_store = FakeVectorStore()

    service = IngestionService(
        file_store=fake_file_store,
        vector_store=fake_vector_store,
        embedding_model=None,
    )

    session = SimpleNamespace(
        id="session-123",
        documents=[],
    )

    monkeypatch.setattr(
        service,
        "validate_upload",
        lambda session, filename, content: None,
    )

    def failing_extraction(*args, **kwargs):
        raise RuntimeError("Document extraction failed")

    monkeypatch.setattr(
        service,
        "extract_document_text",
        failing_extraction,
    )

    with pytest.raises(
        RuntimeError,
        match="Document extraction failed",
    ):
        service.ingest_document(
            session=session,
            filename="sample.txt",
            content=b"Sample content",
        )

    assert len(fake_file_store.deleted_documents) == 1
    assert len(fake_vector_store.deleted_documents) == 1
    assert session.documents == []


def test_ingest_document_marks_status_completed_only_after_success(
    monkeypatch,
):
    class FakeFileStore:
        def save_original(self, session_id, document_id, filename, content):
            return "sample.txt"

    class FakeVectorStore:
        def upsert(self, **kwargs):
            pass

    class FakeEmbeddingModel:
        pass

    service = IngestionService(
        file_store=FakeFileStore(),
        vector_store=FakeVectorStore(),
        embedding_model=FakeEmbeddingModel(),
    )

    session = SimpleNamespace(
        id="session-123",
        documents=[],
    )

    monkeypatch.setattr(
        service,
        "validate_upload",
        lambda session, filename, content: None,
    )

    monkeypatch.setattr(
        service,
        "extract_document_text",
        lambda *args: [{"text": "Sample content"}],
    )

    monkeypatch.setattr(
        service,
        "create_chunks_and_embeddings",
        lambda *args: (
            [{"content": "Sample content"}],
            [[0.1, 0.2, 0.3]],
        ),
    )

    document = service.ingest_document(
        session=session,
        filename="sample.txt",
        content=b"Sample content",
    )

    assert document.status == "completed"
    assert len(session.documents) == 1

def test_ingest_document_does_not_mark_failed_document_completed(
    monkeypatch,
):
    class FakeFileStore:
        def delete_document(self, session_id, document_id):
            pass

    class FakeVectorStore:
        def delete_document(self, session_id, document_id):
            pass

    service = IngestionService(
        file_store=FakeFileStore(),
        vector_store=FakeVectorStore(),
        embedding_model=None,
    )

    session = SimpleNamespace(
        id="session-123",
        documents=[],
    )

    monkeypatch.setattr(
        service,
        "validate_upload",
        lambda *args: None,
    )

    monkeypatch.setattr(
        service,
        "extract_document_text",
        lambda *args: [{"text": "Sample content"}],
    )

    def failing_chunking(*args):
        raise RuntimeError("Chunking failed")

    monkeypatch.setattr(
        service,
        "create_chunks_and_embeddings",
        failing_chunking,
    )

    with pytest.raises(RuntimeError, match="Chunking failed"):
        service.ingest_document(
            session=session,
            filename="sample.txt",
            content=b"Sample content",
        )

    assert session.documents == []


def test_validate_upload_accepts_when_below_document_limit():
    service = IngestionService(
        file_store=None,
        vector_store=None,
        embedding_model=None,
    )

    session = SimpleNamespace(
        documents=[object() for _ in range(settings.MAX_DOCS_PER_SESSION - 1)]
    )

    service.validate_upload(
        session=session,
        filename="sample.txt",
        content=b"Valid text content",
    )

    assert len(session.documents) == settings.MAX_DOCS_PER_SESSION - 1


def test_ingest_document_does_not_add_document_when_validation_fails():
    service = IngestionService(
        file_store=None,
        vector_store=None,
        embedding_model=None,
    )

    session = SimpleNamespace(
        id="session-123",
        documents=[],
    )

    with pytest.raises(HTTPException):
        service.ingest_document(
            session=session,
            filename="malicious.exe",
            content=b"Invalid content",
        )

    assert session.documents == []



def test_delete_document_successfully():
    # Arrange: create fake document metadata
    document = SimpleNamespace(
        id="document-123",
        filename="sample.pdf",
        file_type=".pdf",
        status="completed",
    )

    session = SimpleNamespace(
        id="session-123",
        documents=[document],
    )

    # Mock vector storage
    class FakeVectorStore:
        def __init__(self):
            self.deleted_documents = []

        def delete_document(self, session_id, document_id):
            self.deleted_documents.append(
                (session_id, document_id)
            )

    # Mock file storage
    class FakeFileStore:
        def __init__(self):
            self.deleted_documents = []

        def delete_document(self, session_id, document_id):
            self.deleted_documents.append(
                (session_id, document_id)
            )

    fake_vector_store = FakeVectorStore()
    fake_file_store = FakeFileStore()

    service = IngestionService(
        file_store=fake_file_store,
        vector_store=fake_vector_store,
        embedding_model=None,
    )

    # Act: delete the document
    result = service.delete_document(
        session=session,
        document_id="document-123",
    )

    # Assert: verify successful deletion
    assert result is True

    assert fake_vector_store.deleted_documents == [
        ("session-123", "document-123")
    ]

    assert fake_file_store.deleted_documents == [
        ("session-123", "document-123")
    ]

    assert session.documents == []



def test_delete_document_returns_404_when_not_found():
    # Arrange: create a session without documents
    session = SimpleNamespace(
        id="session-123",
        documents=[],
    )

    service = IngestionService(
        file_store=None,
        vector_store=None,
        embedding_model=None,
    )

    # Act and Assert: deleting an unknown document should fail
    with pytest.raises(HTTPException) as exc_info:
        service.delete_document(
            session=session,
            document_id="unknown-document",
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Document not found."
