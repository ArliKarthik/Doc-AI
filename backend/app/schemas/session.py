from typing import Literal

from pydantic import BaseModel


class SessionRequest(BaseModel):
    action: Literal["start", "ping", "end"]

class SessionInfo(BaseModel):
    session_id: str
    status: Literal["active"]
    expires_after_idle_seconds: int
    idle_seconds_remaining: int
    document: dict | None = None
    limits: dict[str, int]