
import uuid
from pathlib import Path

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    HTTPException,
    Depends
)
from sqlalchemy.orm import Session

from backend.app.database.database import get_db
from backend.app.models.document import Document


router = APIRouter()

UPLOAD_DIR = Path("backend/storage/documents")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 10 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    ".pdf", ".docx", ".xlsx", ".png", ".jpg", ".jpeg"
}


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):

    if not file.filename:
        raise HTTPException(400, "Filename required")

    extension = Path(file.filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, "Unsupported file format")

    document_id = str(uuid.uuid4())
    stored_filename = f"{document_id}{extension}"
    file_path = UPLOAD_DIR / stored_filename

    total_size = 0

    try:
        with file_path.open("wb") as buffer:

            while True:
                chunk = await file.read(1024 * 1024)

                if not chunk:
                    break

                total_size += len(chunk)

                if total_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        413,
                        "File exceeds 10 MB limit"
                    )

                buffer.write(chunk)

        if total_size == 0:
            raise HTTPException(400, "Empty file")

        # Create database record
        new_document = Document(
            id=document_id,
            original_filename=file.filename,
            stored_filename=stored_filename,
            file_type=extension,
            file_size=total_size,
            storage_path=str(file_path),
            status="uploaded"
        )

        db.add(new_document)
        db.commit()
        db.refresh(new_document)

        return {
            "message": "Document uploaded successfully",
            "document_id": new_document.id,
            "filename": new_document.original_filename,
            "file_type": new_document.file_type,
            "file_size": new_document.file_size,
            "status": new_document.status
        }

    except Exception:
        db.rollback()

        if file_path.exists():
            file_path.unlink()

        raise

    finally:
        await file.close()

@router.get("/")
def get_documents(db: Session = Depends(get_db)):

    documents = db.query(Document).order_by(
        Document.uploaded_at.desc()
    ).all()

    return documents

@router.get("/{document_id}")
def get_document(
    document_id: str,
    db: Session = Depends(get_db)
):

    document = db.query(Document).filter(
        Document.id == document_id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    return document

@router.delete("/{document_id}")
def delete_document(
    document_id: str,
    db: Session = Depends(get_db)
):

    document = db.query(Document).filter(
        Document.id == document_id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    file_path = Path(document.storage_path)

    db.delete(document)
    db.commit()

    if file_path.exists():
        file_path.unlink()

    return {
        "message": "Document deleted successfully",
        "document_id": document_id
    }