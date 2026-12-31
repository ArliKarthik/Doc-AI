from functools import lru_cache

from fastapi import HTTPException, Request

from app.clients.embedding_model import EmbeddingModel
from app.clients.gemini_client import GeminiClient
from app.domain.session import Session
from app.services.answer_service import AnswerService
from app.services.ingestion_service import IngestionService
from app.services.retrieval_service import RetrievalService
from app.stores.file_store import FileStore
from app.stores.session_store import session_store
from app.stores.vector_store import VectorStore


@lru_cache
def get_file_store() -> FileStore:
    return FileStore()


@lru_cache
def get_vector_store() -> VectorStore:
    vector_store = VectorStore()
    vector_store.ensure_collection()
    return vector_store


@lru_cache
def get_embedding_model() -> EmbeddingModel:
    return EmbeddingModel()


@lru_cache
def get_ingestion_service() -> IngestionService:
    return IngestionService(
        file_store=get_file_store(),
        vector_store=get_vector_store(),
        embedding_model=get_embedding_model(),
    )


@lru_cache
def get_retrieval_service() -> RetrievalService:
    return RetrievalService(
        vector_store=get_vector_store(),
        embedding_model=get_embedding_model(),
    )


@lru_cache
def get_gemini_client() -> GeminiClient:
    return GeminiClient()


@lru_cache
def get_answer_service() -> AnswerService:
    return AnswerService(
        retrieval_service=get_retrieval_service(),
        gemini_client=get_gemini_client(),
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