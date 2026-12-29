from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException

from app.config import settings
from app.domain.document import Document
from app.processing.chunker import Chunker
from app.processing.cleaner import clean
from app.processing.extractors import (
    extract_docx,
    extract_pdf,
    extract_txt,
)
from app.processing.validators import (
    validate_extension,
    validate_file_size,
    validate_file_type,
)


class IngestionService:
    def __init__(self, file_store, vector_store, embedding_model):
        self.file_store = file_store
        self.vector_store = vector_store
        self.embedding_model = embedding_model
        self.chunker = Chunker()

    def validate_upload(self, session, filename: str, content: bytes):
        # Check the maximum number of documents allowed per session
        if len(session.documents) >= settings.MAX_DOCS_PER_SESSION:
            raise HTTPException(
            status_code=400,
            detail="Maximum 10 documents allowed per session.",
        )

        # Validate the uploaded file
        validate_extension(filename)
        validate_file_size(content)
        validate_file_type(filename, content)

    def extract_document_text(
        self,
        session_id: str,
        document_id: str,
        filename: str,
        content: bytes,
    ):
        # Save the original uploaded file
        file_path = self.file_store.save_original(
            session_id,
            document_id,
            filename,
            content,
        )

        extension = Path(filename).suffix.lower()

        # Extract text based on file type
        if extension == ".pdf":
            extracted_data = extract_pdf(file_path)

            # Apply page limit only to PDF files
            if len(extracted_data) > settings.MAX_PAGES:
                raise HTTPException(
                    status_code=400,
                    detail="PDF exceeds the maximum page limit.",
                )

        elif extension == ".docx":
            extracted_data = extract_docx(file_path)

        elif extension == ".txt":
            extracted_data = extract_txt(file_path)

        else:
            raise HTTPException(
                status_code=415,
                detail="Unsupported file type.",
            )

        # Clean extracted text
        for item in extracted_data:
            item["text"] = clean(item["text"])

        # Save extracted text
        self.file_store.save_text(
            session_id,
            document_id,
            extracted_data,
        )

        return extracted_data

    def create_chunks_and_embeddings(self, filename: str, extracted_data: list):
        extension = Path(filename).suffix.lower()

        # Split extracted text into chunks
        if extension == ".pdf":
            chunks = self.chunker.chunk_pdf(extracted_data)

        elif extension == ".docx":
            chunks = self.chunker.chunk_docx(extracted_data)

        elif extension == ".txt":
            chunks = self.chunker.chunk_txt(extracted_data)

        else:
            raise HTTPException(
                status_code=415,
                detail="Unsupported file type.",
            )

        if not chunks:
            raise HTTPException(
                status_code=422,
                detail="No meaningful text found in the document.",
            )

        # Add document name to every chunk
        for chunk in chunks:
            chunk["document_name"] = filename

        # Generate embeddings
        texts = [chunk["content"] for chunk in chunks]
        vectors = self.embedding_model.embed_documents(texts)

        return chunks, vectors

    def store_document_vectors(
        self,
        session_id: str,
        document_id: str,
        chunks: list,
        vectors: list
    ):
        if len(chunks) != len(vectors):
            raise ValueError(
                "Number of chunks and embeddings must match."
            )

        self.vector_store.upsert(
            session_id=session_id,
            document_id=document_id,
            chunks=chunks,
            vectors=vectors,
        )

    def ingest_document(self, session, filename: str, content: bytes):
        # Step 1: Validate uploaded file and session limit
        self.validate_upload(session, filename, content)

        # Step 2: Generate a unique document ID
        document_id = str(uuid4())

        # Step 3: Create document metadata
        document = Document(
        id=document_id,
        filename=filename,
        file_type=Path(filename).suffix.lower(),
        )

        # Step 4: Mark document as processing
        session.documents.append(document)

        try:
            # Step 5: Extract and clean document text
            extracted_data = self.extract_document_text(
                session.id,
                document_id,
                filename,
                content,
            )

            # Step 6: Generate chunks and embeddings
            chunks, vectors = self.create_chunks_and_embeddings(
                filename,
                extracted_data,
            )

            # Step 7: Store vectors in Qdrant
            self.store_document_vectors(
                session.id,
                document_id,
                chunks,
                vectors,
            )

            # Step 8: Mark document as completed
            document.status = "completed"

            return document
        except Exception:
            try:
                self.vector_store.delete_document(
                    session.id,
                    document_id,
                )
            except Exception:
                pass

            try:
                self.file_store.delete_document(
                    session.id,
                    document_id,
                )
            except Exception:
                pass

            if document in session.documents:
                session.documents.remove(document)

            raise

    
    def delete_document(self, session, document_id: str):
        # Step 1: Find the document in the current session
        document = next(
            (
                doc
                for doc in session.documents
                if doc.id == document_id
            ),
            None,
        )

        # Step 2: Return 404 if the document doesn't exist
        if document is None:
            raise HTTPException(
                status_code=404,
                detail="Document not found.",
            )

        # Step 3: Delete document vectors from Qdrant
        self.vector_store.delete_document(
            session.id,
            document_id,
        )

        # Step 4: Delete original file and extracted text
        self.file_store.delete_document(
            session.id,
            document_id,
        )

        # Step 5: Remove document metadata from session
        session.documents.remove(document)

        return True
