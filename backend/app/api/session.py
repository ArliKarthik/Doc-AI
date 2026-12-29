from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from app.config import settings
from app.dependencies import get_ingestion_service
from app.schemas.session import SessionInfo, SessionRequest
from app.services.ingestion_service import IngestionService
from app.stores.session_store import session_store

router = APIRouter()


def get_session_documents(session):
    return [
        {
            "id": document.id,
            "filename": document.filename,
            "file_type": document.file_type,
            "uploaded_at": document.uploaded_at,
            "status": document.status,
        }
        for document in session.documents
    ]

def start_session(request: Request, response: Response) -> SessionInfo:
    session_id = request.cookies.get("session_id")

    session = None

    if session_id:
        session = session_store.get(session_id)

    if session is None:
        session = session_store.create()
    else:
        session = session_store.touch(session.id)

    response.set_cookie(
        key="session_id",
        value=session.id,
        httponly=True,
        samesite="lax",
    )

    idle_seconds = int(
        (datetime.now(timezone.utc) - session.last_active).total_seconds()
    )

    idle_seconds_remaining = max(
        0,
        settings.SESSION_IDLE_TTL_SECONDS - idle_seconds
        )

    return SessionInfo(
        session_id=session.id,
        status="active",
        expires_after_idle_seconds=settings.SESSION_IDLE_TTL_SECONDS,
        idle_seconds_remaining=idle_seconds_remaining,
        documents=get_session_documents(session),
        limits={
            "max_file_mb": settings.MAX_FILE_MB,
            "max_pages": settings.MAX_PAGES,
        },
    )


def ping_session(request: Request) -> SessionInfo:
    session_id = request.cookies.get("session_id")

    if not session_id:
        raise HTTPException(status_code=401, detail="Session not found")

    session = session_store.touch(session_id)

    if session is None:
        raise HTTPException(status_code=401, detail="Session expired")

    idle_seconds = int(
        (datetime.now(timezone.utc) - session.last_active).total_seconds()
    )

    idle_seconds_remaining = max(
        0,
        settings.SESSION_IDLE_TTL_SECONDS - idle_seconds
        )

    return SessionInfo(
        session_id=session.id,
        status="active",
        expires_after_idle_seconds=settings.SESSION_IDLE_TTL_SECONDS,
        idle_seconds_remaining=idle_seconds_remaining,
        documents=get_session_documents(session),
        limits={
            "max_file_mb": settings.MAX_FILE_MB,
            "max_pages": settings.MAX_PAGES,
        },
    )


def end_session(
    request: Request,
    response: Response,
    ingestion_service: IngestionService,
):
    session_id = request.cookies.get("session_id")

    if session_id:
        session = session_store.get(session_id)

        if session:
            # Delete all documents belonging to this session
            for document in session.documents.copy():
                ingestion_service.delete_document(
                    session=session,
                    document_id=document.id,
                )

            # Delete the session from memory
            session_store.delete(session_id)

    response.delete_cookie(key="session_id")
    response.status_code = 204

    return response



@router.post("/session")
async def manage_session(
    payload: SessionRequest,
    request: Request,
    response: Response,
    ingestion_service: IngestionService = Depends(get_ingestion_service),
):
    if payload.action == "start":
        return start_session(request, response)

    if payload.action == "ping":
        return ping_session(request)

    if payload.action == "end":
        return end_session(request, response, ingestion_service)

    raise HTTPException(
        status_code=400,
        detail="Invalid session action",
    )
