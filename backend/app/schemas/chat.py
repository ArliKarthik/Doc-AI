from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=5000,
    )
    document_ids: list[str] | None = None


class SourceInfo(BaseModel):
    document_id: str
    document_name: str | None = None
    page_number: int | None = None
    section: str | None = None
    chunk_index: int | None = None


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceInfo] = Field(default_factory=list)