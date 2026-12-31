from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domain.chat import ChatMessage
from app.domain.document import Document


@dataclass
class Session:
    id: str
    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    last_active: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    documents: list[Document] = field(default_factory=list)
    history: list[ChatMessage] = field(default_factory=list)