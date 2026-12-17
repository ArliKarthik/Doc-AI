
from datetime import datetime

from pydantic import BaseModel


class DocumentInfo(BaseModel):
    id: str
    filename: str
    file_type: str
    uploaded_at: datetime
    status: str
