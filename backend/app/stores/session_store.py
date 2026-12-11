from datetime import datetime, timedelta, timezone
from threading import Lock
from uuid import uuid4

from app.domain.session import Session


class SessionStore:

    def __init__(self):
        self._sessions: dict[str, Session] = {}
        self._lock = Lock()

    def create(self) -> Session:
        session = Session(id=str(uuid4()))

        with self._lock:
            self._sessions[session.id] = session

        return session

    def get(self, session_id: str) -> Session | None:
        with self._lock:
            return self._sessions.get(session_id)

    def touch(self, session_id: str) -> Session | None:
        with self._lock:
            session = self._sessions.get(session_id)

            if session is not None:
                session.last_active = datetime.now(timezone.utc)

            return session

    def delete(self, session_id: str) -> Session | None:
        with self._lock:
            return self._sessions.pop(session_id, None)

    def list_idle(self, ttl:int) -> list[Session]:
        now = datetime.now(timezone.utc)

        with self._lock:
            return [
                session
                for session in self._sessions.values()
                if now - session.last_active > timedelta(seconds=ttl)
                ]

# Shared SessionStore instance
session_store = SessionStore()