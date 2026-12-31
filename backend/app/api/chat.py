
from fastapi import APIRouter, Depends, HTTPException, status

from app.dependencies import get_answer_service, get_session
from app.domain.session import Session
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.answer_service import AnswerService

router = APIRouter()


@router.post("/chat/ask", response_model=ChatResponse)
def ask_question(
    request: ChatRequest,
    session: Session = Depends(get_session),
    answer_service: AnswerService = Depends(get_answer_service),
):
    try:
        result = answer_service.answer_question(
            session_id=session.id,
            question=request.question,
            document_ids=request.document_ids,
            history=session.history,
        )

        return result

    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
