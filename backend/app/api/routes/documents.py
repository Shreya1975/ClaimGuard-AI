import os
import shutil
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.claim import Claim
from app.models.document import Document
from app.models.audit_log import AuditLog
from app.models.user import User
from app.schemas.document import DocumentResponse
from app.core.config import settings
from app.insurance.document_config import normalize_document_type
from app.utils.file_utils import validate_file_extension, generate_safe_filepath
from app.api.deps import get_current_user

router = APIRouter(tags=["Documents"])

@router.post("/claims/{claim_id}/documents", response_model=List[DocumentResponse], status_code=status.HTTP_201_CREATED)
async def upload_claim_documents(
    claim_id: int,
    files: List[UploadFile] = File(...),
    document_type: Optional[str] = Form("other"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")

    if current_user.role == "customer":
        is_owner = (claim.created_by_id == current_user.id) or (
            claim.contact_email and claim.contact_email.lower() == current_user.email.lower()
        )
        if not is_owner:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to upload documents to this claim."
            )

    uploaded_docs = []
    for file in files:
        if not validate_file_extension(file.filename):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File extension not permitted for '{file.filename}'. Allowed: PDF, PNG, JPG, JPEG, TIFF, BMP."
            )

        safe_name, full_path = generate_safe_filepath(settings.UPLOAD_DIR, file.filename)
        
        # Save file to disk
        try:
            content = await file.read()
            with open(full_path, "wb") as buffer:
                buffer.write(content)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to save file '{file.filename}': {str(e)}"
            )

        file_size = os.path.getsize(full_path)
        if file_size > settings.MAX_FILE_SIZE_MB * 1024 * 1024:
            os.remove(full_path)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File '{file.filename}' exceeds maximum allowed size of {settings.MAX_FILE_SIZE_MB}MB."
            )

        normalized_doc_type = normalize_document_type(document_type, claim.category)
        doc = Document(
            claim_id=claim_id,
            document_type=normalized_doc_type,
            original_filename=file.filename,
            stored_filename=safe_name,
            file_path=full_path,
            file_size=file_size,
            mime_type=file.content_type or "application/octet-stream",
            is_ocr_applied=False
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)

        audit = AuditLog(
            claim_id=claim_id,
            user_id=current_user.id,
            action="DOCUMENT_UPLOADED",
            entity_type="Document",
            entity_id=str(doc.id),
            details={"filename": doc.original_filename, "type": doc.document_type, "size": doc.file_size}
        )
        db.add(audit)
        db.commit()

        uploaded_docs.append(doc)

    return uploaded_docs

@router.get("/claims/{claim_id}/documents", response_model=List[DocumentResponse])
def list_claim_documents(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")

    if current_user.role == "customer":
        is_owner = (claim.created_by_id == current_user.id) or (
            claim.contact_email and claim.contact_email.lower() == current_user.email.lower()
        )
        if not is_owner:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to view documents for this claim."
            )

    docs = db.query(Document).filter(Document.claim_id == claim_id).all()
    return docs

@router.get("/documents/{document_id}", response_model=DocumentResponse)
def get_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    # Customer RBAC: customers may only view documents belonging to their own claims
    if current_user.role == "customer":
        claim = db.query(Claim).filter(Claim.id == doc.claim_id).first()
        is_owner = claim and (
            (claim.created_by_id == current_user.id) or
            (claim.contact_email and claim.contact_email.lower() == current_user.email.lower())
        )
        if not is_owner:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: You do not have permission to view documents for this claim."
            )

    return doc

@router.delete("/documents/{document_id}", status_code=status.HTTP_200_OK)
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    claim = db.query(Claim).filter(Claim.id == doc.claim_id).first()
    if not claim:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Associated claim not found")

    # Customer RBAC: customers can only delete documents from their own draft/submitted claims
    if current_user.role == "customer":
        is_owner = (claim.created_by_id == current_user.id) or (
            claim.contact_email and claim.contact_email.lower() == current_user.email.lower()
        )
        if not is_owner:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: You do not have permission to delete documents from this claim."
            )
        if claim.status in ["investigating", "review_required", "approved", "rejected", "settled"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete documents while a claim is actively being investigated or finalized."
            )

    if os.path.exists(doc.file_path):
        try:
            os.remove(doc.file_path)
        except Exception:
            pass

    claim_id = doc.claim_id
    filename = doc.original_filename
    db.delete(doc)
    db.commit()

    audit = AuditLog(
        claim_id=claim_id,
        user_id=current_user.id,
        action="DOCUMENT_DELETED",
        entity_type="Document",
        entity_id=str(document_id),
        details={"filename": filename}
    )
    db.add(audit)
    db.commit()

    return {"message": f"Document {filename} deleted successfully"}
