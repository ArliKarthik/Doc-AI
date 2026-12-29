from functools import lru_cache

from fastapi import HTTPException, Request

from app.clients.embedding_model import EmbeddingModel
from app.domain.session import Session
from app.services.ingestion_service import IngestionService
from app.stores.file_store import FileStore
from app.stores.session_store import session_store
from app.stores.vector_store import VectorStore


@lru_cache
def get_ingestion_service() -> IngestionService:
    file_store = FileStore()
    vector_store = VectorStore()
    embedding_model = EmbeddingModel()

    vector_store.ensure_collection()

    return IngestionService(
        file_store=file_store,
        vector_store=vector_store,
        embedding_model=embedding_model,
    )


def get_session(request: Request) -> Session:
    session_id = request.cookies.get("session_id")

    if not session_id:
        raise HTTPException(
            status_code=401,
            detail="Session not found",
        )

    session = session_store.get(session_id)

    if session is None:
        raise HTTPException(
            status_code=401,
            detail="Session expired",
        )

    session = session_store.touch(session_id)

    return session
