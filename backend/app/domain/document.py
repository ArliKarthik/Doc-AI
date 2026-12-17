from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class Document:
    id: str
    filename: str
    file_type: str
    uploaded_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    status: str = "processing"