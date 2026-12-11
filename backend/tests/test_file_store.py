from app.stores.file_store import FileStore


def test_save_original(tmp_path):
    file_store = FileStore()
    file_store.temp_dir = tmp_path

    content = b"This is a sample PDF content"

    saved_path = file_store.save_original(
        session_id="session-123",
        document_id="document-456",
        filename="sample.pdf",
        content=content
    )

    assert saved_path.exists()
    assert saved_path.name == "original.pdf"
    assert saved_path.read_bytes() == content


def test_save_text(tmp_path):
    file_store = FileStore()
    file_store.temp_dir = tmp_path

    text = {
        "page_number": 1,
        "content": "This is sample document text."
    }

    saved_path = file_store.save_text(
        session_id="session-123",
        document_id="document-456",
        text=text
    )

    assert saved_path.exists()
    assert saved_path.name == "text.json"


def test_load_text(tmp_path):
    file_store = FileStore()
    file_store.temp_dir = tmp_path

    text = {
        "page_number": 1,
        "content": "This is sample document text."
    }

    file_store.save_text(
        session_id="session-123",
        document_id="document-456",
        text=text
    )

    loaded_text = file_store.load_text(
        session_id="session-123",
        document_id="document-456"
    )

    assert loaded_text == text


def test_delete_document(tmp_path):
    file_store = FileStore()
    file_store.temp_dir = tmp_path

    file_store.save_original(
        session_id="session-123",
        document_id="document-456",
        filename="sample.pdf",
        content=b"Sample PDF content"
    )

    file_store.delete_document(
        session_id="session-123",
        document_id="document-456"
    )

    document_dir = (
        tmp_path / "session-123" / "document-456"
    )

    assert not document_dir.exists()


def test_delete_session(tmp_path):
    file_store = FileStore()
    file_store.temp_dir = tmp_path

    file_store.save_original(
        session_id="session-123",
        document_id="document-456",
        filename="sample.pdf",
        content=b"Sample PDF content"
    )

    file_store.delete_session("session-123")

    session_dir = tmp_path / "session-123"

    assert not session_dir.exists()