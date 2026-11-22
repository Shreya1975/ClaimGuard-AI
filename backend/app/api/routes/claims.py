import uuid
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone, date
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.database.session import get_db
from app.models.claim import Claim
from app.models.document import Document
from app.models.extracted_field import ExtractedField
from app.models.agent_finding import AgentFinding
from app.models.risk_assessment import RiskAssessment
from app.models.investigation_report import InvestigationReport
from app.models.review_decision import ReviewDecision
from app.models.audit_log import AuditLog
from app.models.user import User
from app.insurance.document_config import get_required_documents
from app.schemas.claim import (
    ClaimCreate,
    ClaimUpdate,
    ClaimResponse,
    ClaimListResponse,
    FNOLCreate,
    FNOLResponse,
    ClaimComplexityResponse,
    AnomalyDetectionResponse
)
from app.schemas.investigation import EvidenceLineageNode
from app.services.complexity_service import complexity_service
from app.ml.anomaly_detector import claim_anomaly_detector
from app.api.deps import get_current_user

router = APIRouter(prefix="/claims", tags=["Claims"])

@router.post("/fnol", response_model=FNOLResponse, status_code=status.HTTP_201_CREATED)
def submit_fnol(
    fnol_in: FNOLCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Intelligent FNOL (First Notice of Loss) Intake.
    Registers a new claim, persists contact details, incident telemetry, and returns
    claim registration status with required document checklist.
    """
    claim_amount = fnol_in.claim_amount or fnol_in.estimated_damage_amount
    claim_num = f"CLM-{datetime.now().year}-{uuid.uuid4().hex[:6].upper()}"

    claim = Claim(
        claim_number=claim_num,
        category=fnol_in.category.lower().strip(),
        customer_name=fnol_in.customer_name.strip(),
        policy_number=fnol_in.policy_number.strip(),
        claim_amount=float(claim_amount),
        estimated_damage_amount=float(fnol_in.estimated_damage_amount),
        incident_date=fnol_in.incident_date,
        incident_time=fnol_in.incident_time.strip() if fnol_in.incident_time else None,
        incident_location=fnol_in.incident_location.strip(),
        incident_description=fnol_in.incident_description.strip(),
        contact_email=fnol_in.contact_email.strip() if fnol_in.contact_email else None,
        contact_phone=fnol_in.contact_phone.strip() if fnol_in.contact_phone else None,
        third_party_involved=fnol_in.third_party_involved,
        third_party_details=fnol_in.third_party_details,
        details=fnol_in.details,
        created_by_id=current_user.id,
        status="submitted",
        complexity_level="low"
    )
    db.add(claim)
    db.commit()
    db.refresh(claim)

    # Initial Complexity evaluation
    comp = complexity_service.evaluate_complexity(
        claim_amount=claim.claim_amount,
        category=claim.category,
        document_count=0,
        inconsistencies=[],
        missing_documents=get_required_documents(claim.category),
        third_party_involved=claim.third_party_involved
    )
    claim.complexity_level = comp["complexity_level"]
    claim.complexity_reasons = comp["reasons"]
    db.commit()

    # Audit log
    audit = AuditLog(
        claim_id=claim.id,
        user_id=current_user.id,
        action="FNOL_SUBMITTED",
        entity_type="Claim",
        entity_id=str(claim.id),
        details={
            "claim_number": claim.claim_number,
            "category": claim.category,
            "estimated_damage": claim.estimated_damage_amount,
            "third_party": claim.third_party_involved
        }
    )
    db.add(audit)
    db.commit()

    req_docs = get_required_documents(claim.category)
    return {
        "claim_id": claim.id,
        "claim_number": claim.claim_number,
        "registration_status": "registered_pending_documents",
        "customer_name": claim.customer_name,
        "policy_number": claim.policy_number,
        "category": claim.category,
        "incident_date": claim.incident_date,
        "estimated_damage_amount": claim.estimated_damage_amount,
        "created_at": claim.created_at,
        "required_documents": req_docs,
        "message": f"First Notice of Loss (FNOL) accepted. Unique Claim ID: {claim.claim_number}. Please upload supporting documentation."
    }

@router.post("", response_model=ClaimResponse, status_code=status.HTTP_201_CREATED)
def create_claim(
    claim_in: ClaimCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    claim_num = f"CLM-{datetime.now().year}-{uuid.uuid4().hex[:6].upper()}"
    
    claim = Claim(
        claim_number=claim_num,
        category=claim_in.category.lower().strip(),
        customer_name=claim_in.customer_name.strip(),
        policy_number=claim_in.policy_number.strip(),
        claim_amount=claim_in.claim_amount,
        estimated_damage_amount=claim_in.estimated_damage_amount or claim_in.claim_amount,
        incident_date=claim_in.incident_date,
        incident_time=claim_in.incident_time,
        incident_location=claim_in.incident_location,
        incident_description=claim_in.incident_description.strip(),
        contact_email=claim_in.contact_email,
        contact_phone=claim_in.contact_phone,
        third_party_involved=claim_in.third_party_involved,
        third_party_details=claim_in.third_party_details,
        details=claim_in.details,
        created_by_id=current_user.id,
        status="submitted"
    )
    db.add(claim)
    db.commit()
    db.refresh(claim)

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
    is_customer = current_user.role == "customer"

    # Enforce policyholder boundary
    if is_customer:
        query = query.filter(
            (Claim.created_by_id == current_user.id) |
            (Claim.contact_email == current_user.email)
        )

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

    results = []
    for c in claims:
        # Customers do not see internal risk scores or ML anomaly flags
        ra = db.query(RiskAssessment).filter(RiskAssessment.claim_id == c.id).first() if not is_customer else None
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
            "complexity_level": c.complexity_level or "low" if not is_customer else None,
            "ml_is_anomaly": bool(c.ml_is_anomaly) if not is_customer else False,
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
    
    # Ownership verification for customers
    if current_user.role == "customer":
        is_owner = (claim.created_by_id == current_user.id) or (
            claim.contact_email and claim.contact_email.lower() == current_user.email.lower()
        )
        if not is_owner:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have access to view this claim."
            )
            
    return claim

@router.get("/{claim_id}/complexity", response_model=ClaimComplexityResponse)
def get_claim_complexity(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Returns transparent claim complexity classification metrics and reasons.
    Restricted to insurance employees.
    """
    if current_user.role == "customer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Claim complexity metrics are restricted to internal claims personnel."
        )

    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")

    docs = db.query(Document).filter(Document.claim_id == claim_id).all()
    findings = db.query(AgentFinding).filter(AgentFinding.claim_id == claim_id).all()
    rep = db.query(InvestigationReport).filter(InvestigationReport.claim_id == claim_id).first()

    missing_docs = rep.missing_documents if rep else []
    findings_dicts = [{"severity": f.severity, "finding_type": f.finding_type} for f in findings]

    comp = complexity_service.evaluate_complexity(
        claim_amount=claim.claim_amount,
        category=claim.category,
        document_count=len(docs),
        inconsistencies=findings_dicts,
        missing_documents=missing_docs,
        third_party_involved=bool(claim.third_party_involved),
        policy_exclusions_triggered=any(f.finding_type == "coverage_exclusion" for f in findings)
    )

    return {
        "claim_id": claim.id,
        "claim_number": claim.claim_number,
        "complexity_level": comp["complexity_level"],
        "complexity_score": comp["complexity_score"],
        "reasons": comp["reasons"],
        "recommended_reviewer_tier": comp["recommended_reviewer_tier"],
        "metrics": comp["metrics"]
    }

@router.get("/{claim_id}/anomaly", response_model=AnomalyDetectionResponse)
def get_claim_anomaly_analysis(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Hybrid Anomaly Analysis: Combines deterministic rule-based checks and
    scikit-learn Isolation Forest multivariate statistical detection.
    Restricted to insurance employees.
    """
    if current_user.role == "customer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Anomaly metrics and statistical analysis are restricted to insurance investigators."
        )

    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")

    docs = db.query(Document).filter(Document.claim_id == claim_id).all()
    findings = db.query(AgentFinding).filter(AgentFinding.claim_id == claim_id).all()
    rep = db.query(InvestigationReport).filter(InvestigationReport.claim_id == claim_id).first()

    rule_anomalies = []
    for f in findings:
        if f.status in ["inconsistent", "flagged"]:
            rule_anomalies.append({
                "rule": f.title or f.field,
                "finding_type": f.finding_type,
                "severity": f.severity,
                "description": f.explanation,
                "evidence_sources": f.evidence_docs
            })

    # Prepare features for ML prediction
    missing_docs = rep.missing_documents if rep else []
    est_field = db.query(ExtractedField).filter(
        ExtractedField.claim_id == claim_id,
        ExtractedField.field_name.in_(["repair_estimate", "estimate_amount"])
    ).first()
    est_amt = claim.estimated_damage_amount
    if not est_amt and est_field and est_field.field_value:
        try:
            est_amt = float(est_field.field_value)
        except (ValueError, TypeError):
            pass
    if not est_amt:
        est_amt = claim.claim_amount

    ml_input = {
        "claim_amount": claim.claim_amount,
        "estimated_damage_amount": est_amt,
        "incident_date": claim.incident_date,
        "created_at": claim.created_at,
        "category": claim.category,
        "third_party_involved": claim.third_party_involved,
        "documents": [d.id for d in docs],
        "missing_documents": missing_docs,
        "inconsistencies": [f for f in findings if f.status == "inconsistent"],
        "high_severity_findings": [f for f in findings if f.severity == "high"]
    }

    ml_prediction = claim_anomaly_detector.predict(ml_input)

    # Combined assessment text
    is_ml_anom = ml_prediction["is_anomaly"]
    rule_count = len(rule_anomalies)

    if is_ml_anom and rule_count > 0:
        combined = f"High Anomaly: Both deterministic rules ({rule_count} contradictions) and ML Isolation Forest indicate statistical and documentary atypicality."
    elif is_ml_anom:
        combined = "Statistical Outlier: Isolation Forest detected atypical multivariate financial/documentary features, though explicit rules passed."
    elif rule_count > 0:
        combined = f"Rule Flagged: {rule_count} specific documentary contradictions identified by deterministic cross-document rules."
    else:
        combined = "Normal Distribution: Claim exhibits standard financial and documentary characteristics consistent with verified historical claims."

    return {
        "claim_id": claim.id,
        "claim_number": claim.claim_number,
        "rule_based_anomalies": rule_anomalies,
        "ml_anomaly_detection": ml_prediction,
        "combined_assessment": combined,
        "limitations_disclaimer": ml_prediction["limitations_disclaimer"]
    }

@router.get("/{claim_id}/evidence-lineage", response_model=EvidenceLineageNode)
def get_claim_evidence_lineage(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Returns end-to-end evidence traceability and data lineage.
    Links: Claim -> Uploaded Doc -> Page -> Extracted Field -> Finding -> Risk Assessment -> Human Review.
    Restricted to insurance employees.
    """
    if current_user.role == "customer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Evidence lineage graphs are restricted to claims officers and audit personnel."
        )

    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")

    docs = db.query(Document).filter(Document.claim_id == claim_id).all()
    fields = db.query(ExtractedField).filter(ExtractedField.claim_id == claim_id).all()
    findings = db.query(AgentFinding).filter(AgentFinding.claim_id == claim_id).all()
    ra = db.query(RiskAssessment).filter(RiskAssessment.claim_id == claim_id).first()
    decisions = db.query(ReviewDecision).filter(ReviewDecision.claim_id == claim_id).all()

    docs_data = [{
        "id": d.id,
        "document_type": d.document_type,
        "original_filename": d.original_filename,
        "page_count": d.page_count,
        "is_scanned": d.is_scanned,
        "ocr_processed": d.ocr_processed,
        "uploaded_at": d.uploaded_at
    } for d in docs]

    fields_data = [{
        "id": f.id,
        "document_id": f.document_id,
        "field_name": f.field_name,
        "field_value": f.field_value,
        "page_number": f.page_number,
        "confidence": f.confidence,
        "extraction_method": f.extraction_method
    } for f in fields]

    findings_data = [{
        "id": f.id,
        "title": f.title or f.field,
        "finding_type": f.finding_type,
        "field": f.field,
        "expected_value": f.expected_value,
        "found_value": f.found_value,
        "status": f.status,
        "severity": f.severity,
        "explanation": f.explanation,
        "evidence_docs": f.evidence_docs or [],
        "is_disputed": f.is_disputed,
        "is_resolved": f.is_resolved
    } for f in findings]

    risk_data = {
        "risk_score": ra.risk_score if ra else 0.0,
        "risk_category": ra.risk_category if ra else "low",
        "complexity_level": claim.complexity_level or "low",
        "ml_is_anomaly": bool(claim.ml_is_anomaly),
        "factor_breakdown": ra.factor_breakdown if ra else []
    }

    decisions_data = [{
        "id": d.id,
        "decision": d.decision,
        "reviewer_name": d.reviewer.full_name if d.reviewer else "Officer",
        "approved_amount": d.approved_amount,
        "notes": d.notes,
        "created_at": d.created_at
    } for d in decisions]

    return {
        "claim_id": claim.id,
        "claim_number": claim.claim_number,
        "customer_name": claim.customer_name,
        "documents": docs_data,
        "extracted_evidence": fields_data,
        "verification_findings": findings_data,
        "risk_and_anomaly": risk_data,
        "human_decisions": decisions_data
    }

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

    # Customer RBAC: customers may only update their own claims and cannot alter status directly
    if current_user.role == "customer":
        is_owner = (claim.created_by_id == current_user.id) or (
            claim.contact_email and claim.contact_email.lower() == current_user.email.lower()
        )
        if not is_owner:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: You do not have permission to modify this claim."
            )
        if "status" in update_data:
            del update_data["status"]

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
    # RBAC: Claim deletion strictly restricted to administrators and claims officers
    if current_user.role not in ["admin", "officer"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Claim deletion is strictly restricted to claims officers and administrators."
        )

    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")

    claim_num = claim.claim_number
    db.delete(claim)
    db.commit()

    return {"message": f"Claim {claim_num} successfully deleted"}
