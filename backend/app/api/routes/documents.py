"""Upload, list and delete documents."""

import logging
import tempfile
from pathlib import Path
from fastapi import APIRouter, HTTPException, UploadFile, Depends
from app.config import settings
from app.core.ingestion import EmptyDocumentError, ingest_pdf
from app.core.documents import list_documents, delete_document
from app.api.schemas import DocumentOut
from app.api.deps import get_current_user

router = APIRouter(prefix="/api/v1")
logger = logging.getLogger(__name__)


@router.post("/documents", response_model=DocumentOut, status_code=201)
def upload_document(file: UploadFile, user_id: str = Depends(get_current_user)) -> DocumentOut:
    limit = settings.max_upload_mb * 1024 * 1024
    data = file.file.read(limit + 1)       # read at most one byte over the limit

    if len(data) > limit:
        raise HTTPException(status_code=413, detail="File too large")
    if not data.startswith(b"%PDF-"):
        raise HTTPException(status_code=415, detail="Only PDF files are accepted")
  
    display_name = Path(file.filename or "document.pdf").name   # keeps only the file name, drops any folders
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "upload.pdf"      # a name WE choose
        path.write_bytes(data)
        try:
            doc_id, chunks = ingest_pdf(path, user_id, display_name=display_name)
        except ConnectionError:
            logger.exception("Ollama unreachable during upload")          # for you
            raise HTTPException(
                status_code=503,
                detail="The answer service is unavailable. Please try again shortly.",   # for the user
            )
        except EmptyDocumentError:
            logger.warning("Upload rejected: no readable text")
            raise HTTPException(status_code=422, detail="No readable text found")
    return DocumentOut(
        doc_id=doc_id,
        name=display_name,
        chunks=chunks
)

@router.get("/documents", response_model=list[DocumentOut])
def get_documents(user_id: str = Depends(get_current_user)) -> list[DocumentOut]:
    return list_documents(user_id)

@router.delete("/documents/{doc_id}", status_code=204)
def remove_document(doc_id: str,user_id: str = Depends(get_current_user) ):
    removed = delete_document(doc_id, user_id)
    if removed == 0:
        raise HTTPException(status_code=404, detail="Document not found")
    return None