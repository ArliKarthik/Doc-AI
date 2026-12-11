
from fastapi import HTTPException, Request

from app.domain.session import Session
from app.stores.session_store import session_store


def get_session(request: Request) -> Session:
    session_id = request.cookies.get("session_id")

    if not session_id:
        raise HTTPException(
            status_code=401,
            detail="Session not found"
        )

    session = session_store.get(session_id)

    if session is None:
        raise HTTPException(
            status_code=401,
            detail="Session expired"
        )

    session = session_store.touch(session_id)

    return session
