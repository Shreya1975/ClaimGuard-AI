from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.database.session import get_db
from app.models.claim import Claim
from app.models.audit_log import AuditLog
from app.models.user import User
from app.api.deps import get_current_user

router = APIRouter(prefix="/claims/{claim_id}", tags=["Audit"])

@router.get("/audit-logs")
def get_claim_audit_logs(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")

    logs = db.query(AuditLog).filter(AuditLog.claim_id == claim_id).order_by(desc(AuditLog.created_at)).all()
    results = []
    for l in logs:
        results.append({
            "id": l.id,
            "claim_id": l.claim_id,
            "user_id": l.user_id,
            "user_name": l.user.full_name if l.user else "System / Agent",
            "action": l.action,
            "entity_type": l.entity_type,
            "entity_id": l.entity_id,
            "details": l.details,
            "created_at": l.created_at
        })
    return results
