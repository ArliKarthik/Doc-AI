from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.document import DocumentInfo


class SessionRequest(BaseModel):
    action: Literal["start", "ping", "end"]

class SessionInfo(BaseModel):
    session_id: str
    status: Literal["active"]
    expires_after_idle_seconds: int
    idle_seconds_remaining: int
    documents: list[DocumentInfo] = Field(default_factory=list)
    limits: dict[str, int]