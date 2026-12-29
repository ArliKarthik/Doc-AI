
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.dependencies import get_ingestion_service, get_session
from app.domain.session import Session
from app.schemas.document import DocumentInfo
from app.services.ingestion_service import IngestionService

router = APIRouter()


@router.post("/documents/upload", response_model=DocumentInfo)
async def upload_document(
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
    ingestion_service: IngestionService = Depends(get_ingestion_service),
):
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required.",
        )

    content = await file.read()

    document = ingestion_service.ingest_document(
        session=session,
        filename=file.filename,
        content=content,
    )

    return document



@router.get("/documents", response_model=list[DocumentInfo])
async def list_documents(
    session: Session = Depends(get_session),
):
    return session.documents



@router.delete("/documents/{document_id}")
def delete_document(
    document_id: str,
    session: Session = Depends(get_session),
    ingestion_service: IngestionService = Depends(get_ingestion_service),
):
    ingestion_service.delete_document(
        session=session,
        document_id=document_id,
    )

    return {"message": "Document deleted successfully."}
