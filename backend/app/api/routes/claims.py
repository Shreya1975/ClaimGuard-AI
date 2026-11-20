import uuid
from typing import List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.database.session import get_db
from app.models.claim import Claim
from app.models.risk_assessment import RiskAssessment
from app.models.audit_log import AuditLog
from app.models.user import User
from app.schemas.claim import ClaimCreate, ClaimUpdate, ClaimResponse, ClaimListResponse
from app.api.deps import get_current_user

router = APIRouter(prefix="/claims", tags=["Claims"])

@router.post("", response_model=ClaimResponse, status_code=status.HTTP_201_CREATED)
def create_claim(
    claim_in: ClaimCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Generate unique claim number like CLM-2026-XXXX
    claim_num = f"CLM-{datetime.now().year}-{uuid.uuid4().hex[:6].upper()}"
    
    claim = Claim(
        claim_number=claim_num,
        category=claim_in.category.lower().strip(),
        customer_name=claim_in.customer_name.strip(),
        policy_number=claim_in.policy_number.strip(),
        claim_amount=claim_in.claim_amount,
        incident_date=claim_in.incident_date,
        incident_description=claim_in.incident_description.strip(),
        details=claim_in.details,
        created_by_id=current_user.id,
        status="submitted"
    )
    db.add(claim)
    db.commit()
    db.refresh(claim)

    # Log audit event
    audit = AuditLog(
        claim_id=claim.id,
        user_id=current_user.id,
        action="CLAIM_CREATED",
        entity_type="Claim",
        entity_id=str(claim.id),
        details={"claim_number": claim.claim_number, "category": claim.category, "amount": claim.claim_amount}
    )
    db.add(audit)
    db.commit()

    return claim

@router.get("", response_model=List[ClaimListResponse])
def list_claims(
    category: Optional[str] = Query(None, description="motor or property"),
    status: Optional[str] = Query(None, description="submitted, investigating, review_required, etc."),
    search: Optional[str] = Query(None, description="Search by customer, claim number, or policy number"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Claim)

    if category:
        query = query.filter(Claim.category == category.lower().strip())
    if status:
        query = query.filter(Claim.status == status)
    if search:
        s = f"%{search.strip()}%"
        query = query.filter(
            (Claim.claim_number.ilike(s)) |
            (Claim.customer_name.ilike(s)) |
            (Claim.policy_number.ilike(s))
        )

    claims = query.order_by(desc(Claim.created_at)).all()

    # Enrich with risk assessment
    results = []
    for c in claims:
        ra = db.query(RiskAssessment).filter(RiskAssessment.claim_id == c.id).first()
        results.append({
            "id": c.id,
            "claim_number": c.claim_number,
            "category": c.category,
            "customer_name": c.customer_name,
            "policy_number": c.policy_number,
            "claim_amount": c.claim_amount,
            "incident_date": c.incident_date,
            "status": c.status,
            "created_at": c.created_at,
            "risk_score": ra.risk_score if ra else None,
            "risk_category": ra.risk_category if ra else None
        })

    return results

@router.get("/{claim_id}", response_model=ClaimResponse)
def get_claim(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")
    return claim

@router.put("/{claim_id}", response_model=ClaimResponse)
def update_claim(
    claim_id: int,
    claim_update: ClaimUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")

    update_data = claim_update.model_dump(exclude_unset=True)
    for field, val in update_data.items():
        setattr(claim, field, val)

    db.commit()
    db.refresh(claim)

    audit = AuditLog(
        claim_id=claim.id,
        user_id=current_user.id,
        action="CLAIM_UPDATED",
        entity_type="Claim",
        entity_id=str(claim.id),
        details={"updated_fields": list(update_data.keys())}
    )
    db.add(audit)
    db.commit()

    return claim

@router.delete("/{claim_id}", status_code=status.HTTP_200_OK)
def delete_claim(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")

    claim_num = claim.claim_number
    db.delete(claim)
    db.commit()

    return {"message": f"Claim {claim_num} successfully deleted"}
