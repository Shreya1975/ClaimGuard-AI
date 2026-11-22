from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.claim import Claim
from app.models.review_decision import ReviewDecision
from app.models.agent_finding import AgentFinding
from app.models.audit_log import AuditLog
from app.models.user import User
from app.schemas.review import ReviewDecisionCreate, ReviewDecisionResponse, DisputeFindingRequest
from app.api.deps import get_current_user

router = APIRouter(prefix="/claims/{claim_id}", tags=["Human Review"])

@router.post("/review", response_model=ReviewDecisionResponse, status_code=status.HTTP_201_CREATED)
def record_review_decision(
    claim_id: int,
    decision_in: ReviewDecisionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role == "customer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Review and adjudication actions are restricted to authorized insurance officers."
        )

    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")

    decision = ReviewDecision(
        claim_id=claim_id,
        officer_id=current_user.id,
        decision_type=decision_in.decision_type,
        notes=decision_in.notes,
        requested_items=decision_in.requested_items
    )
    db.add(decision)

    # Update claim status based on human decision
    if decision_in.decision_type == "approve_routine":
        claim.status = "approved_routine"
    elif decision_in.decision_type == "escalate":
        claim.status = "escalated"
    elif decision_in.decision_type == "request_info":
        claim.status = "info_requested"
    elif decision_in.decision_type == "close_claim":
        claim.status = "closed"

    db.commit()
    db.refresh(decision)

    # Audit log
    audit = AuditLog(
        claim_id=claim_id,
        user_id=current_user.id,
        action="REVIEW_DECISION_RECORDED",
        entity_type="ReviewDecision",
        entity_id=str(decision.id),
        details={"decision_type": decision.decision_type, "notes": decision.notes}
    )
    db.add(audit)
    db.commit()

    return {
        "id": decision.id,
        "claim_id": decision.claim_id,
        "officer_id": decision.officer_id,
        "officer_name": current_user.full_name,
        "decision_type": decision.decision_type,
        "notes": decision.notes,
        "requested_items": decision.requested_items,
        "created_at": decision.created_at
    }

@router.post("/request-information", response_model=ReviewDecisionResponse)
def request_information(
    claim_id: int,
    decision_in: ReviewDecisionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    decision_in.decision_type = "request_info"
    return record_review_decision(claim_id, decision_in, db, current_user)

@router.post("/escalate", response_model=ReviewDecisionResponse)
def escalate_claim(
    claim_id: int,
    decision_in: ReviewDecisionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    decision_in.decision_type = "escalate"
    return record_review_decision(claim_id, decision_in, db, current_user)

@router.post("/findings/{finding_id}/resolve")
def resolve_finding(
    claim_id: int,
    finding_id: int,
    notes: Dict[str, Any],
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    finding = db.query(AgentFinding).filter(
        AgentFinding.id == finding_id,
        AgentFinding.claim_id == claim_id
    ).first()
    if not finding:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Finding not found")

    finding.is_resolved = True
    db.commit()

    audit = AuditLog(
        claim_id=claim_id,
        user_id=current_user.id,
        action="FINDING_RESOLVED",
        entity_type="AgentFinding",
        entity_id=str(finding_id),
        details={"reason": notes.get("notes", "Resolved by officer")}
    )
    db.add(audit)
    db.commit()

    return {"message": "Finding marked as resolved"}

@router.post("/findings/{finding_id}/dispute")
def dispute_finding(
    claim_id: int,
    finding_id: int,
    req: DisputeFindingRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    finding = db.query(AgentFinding).filter(
        AgentFinding.id == finding_id,
        AgentFinding.claim_id == claim_id
    ).first()
    if not finding:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Finding not found")

    finding.is_disputed = True
    db.commit()

    audit = AuditLog(
        claim_id=claim_id,
        user_id=current_user.id,
        action="FINDING_DISPUTED",
        entity_type="AgentFinding",
        entity_id=str(finding_id),
        details={"notes": req.notes}
    )
    db.add(audit)
    db.commit()

    return {"message": "Finding marked as disputed with officer notes"}
