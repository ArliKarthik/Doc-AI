from fastapi import FastAPI

from app.api.chat import router as chat_router
from app.api.documents import router as documents_router
from app.api.health import router as health_router
from app.api.session import router as session_router

app = FastAPI(
    title="Document Chat Assistant",
    description="A session-based RAG application",
    version="0.1.0"
)

app.include_router(health_router, prefix="/api/v1")
app.include_router(session_router, prefix="/api/v1")
app.include_router(documents_router, prefix="/api/v1")
app.include_router(chat_router, prefix="/api/v1")