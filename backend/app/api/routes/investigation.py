from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.claim import Claim
from app.models.document import Document
from app.models.extracted_field import ExtractedField
from app.models.agent_finding import AgentFinding
from app.models.agent_run import AgentRun
from app.models.risk_assessment import RiskAssessment
from app.models.investigation_report import InvestigationReport
from app.models.review_decision import ReviewDecision
from app.models.audit_log import AuditLog
from app.schemas.investigation import (
    AgentFindingResponse,
    AgentRunResponse,
    InvestigationReportResponse,
    InvestigationStatusResponse,
    FindingActionRequest,
)
from app.schemas.risk import RiskAssessmentResponse
from app.insurance.risk_config import (
    CATEGORY_MAX_POINTS,
    RISK_LEVEL_LABELS,
    RISK_RECOMMENDATIONS,
    RISK_GOVERNANCE_DISCLAIMER,
    LOW_RISK_MAX_SCORE,
)
from app.workflows.graph import execute_claim_investigation
from app.services.pdf_report_service import PDFReportService
from app.api.deps import get_current_user
from app.models.user import User
from app.utils.logger import logger

router = APIRouter(prefix="/claims/{claim_id}", tags=["Investigation"])


def _build_risk_assessment_response(
    ra: RiskAssessment,
    rep: Optional[InvestigationReport],
    claim: Optional[Claim],
) -> Dict[str, Any]:
    """
    Constructs the structured Explainable Risk Assessment API payload using
    the persisted RiskAssessment as the single source of truth (never recalculates
    a different score on read). Gracefully handles pre-migration legacy reports.
    """
    meta = (rep.anomaly_results if rep and isinstance(rep.anomaly_results, dict) else {})
    is_new_model = meta.get("scoring_model") == "evidence_based_weighted_scoring_v1"

    cat_key = (ra.risk_category or "low").lower().strip()
    risk_level = meta.get("risk_level") or RISK_LEVEL_LABELS.get(cat_key, "Low")

    stored_factors = ra.factor_breakdown if isinstance(ra.factor_breakdown, list) else []
    normalized_factors = []
    for f in stored_factors:
        if not isinstance(f, dict):
            continue
        title = f.get("factor") or f.get("rule") or "Risk indicator"
        expl = f.get("explanation") or f.get("reason") or ""
        normalized_factors.append({
            "factor": title,
            "rule": title,
            "category": f.get("category"),
            "points": f.get("points", 0),
            "max_points": f.get("max_points", 0),
            "severity": str(f.get("severity", "Low")).title(),
            "explanation": expl,
            "reason": expl,
            "evidence": f.get("evidence") or [],
        })

    if is_new_model:
        category_breakdown = meta.get("category_breakdown") or {k: 0 for k in CATEGORY_MAX_POINTS}
        assessment_complete = bool(meta.get("assessment_complete", True))
        incomplete_reasons = list(meta.get("incomplete_reasons") or [])
        amount_ratio = meta.get("amount_ratio")
        submission_delay_days = meta.get("submission_delay_days")
        contradictions = list(meta.get("contradictions") or [])
        missing_documents = list(meta.get("missing_documents") if meta.get("missing_documents") is not None else (rep.missing_documents if rep else []))
        coverage_issues = list(meta.get("coverage_issues") or [])
        recommendation = meta.get("recommendation") or RISK_RECOMMENDATIONS.get(cat_key, "Routine claim review")
        human_review_required = bool(meta.get("human_review_required", ra.risk_score > LOW_RISK_MAX_SCORE or not assessment_complete))
    else:
        # Backward-compatible presentation for legacy stored assessments
        category_breakdown = {k: 0 for k in CATEGORY_MAX_POINTS}
        for nf in normalized_factors:
            cat = nf.get("category")
            if cat in category_breakdown:
                category_breakdown[cat] += int(round(float(nf.get("points", 0))))
        assessment_complete = False
        incomplete_reasons = [
            "This claim was assessed using the previous scoring model. Re-run AI Investigation to generate a full evidence-based category breakdown."
        ]
        amount_ratio = None
        if claim and claim.claim_amount is not None and claim.estimated_damage_amount and claim.estimated_damage_amount > 0:
            amount_ratio = round(float(claim.claim_amount) / float(claim.estimated_damage_amount), 2)
        submission_delay_days = None
        if claim and claim.incident_date and claim.created_at:
            sub_d = claim.created_at.date() if hasattr(claim.created_at, "date") else claim.created_at
            submission_delay_days = (sub_d - claim.incident_date).days
        contradictions = []
        missing_documents = list(rep.missing_documents) if (rep and rep.missing_documents) else []
        coverage_issues = []
        recommendation = RISK_RECOMMENDATIONS.get(cat_key, "Routine claim review")
        if cat_key == "low":
            recommendation = "Manual verification required — re-run investigation with updated risk model"
        human_review_required = True

    return {
        "id": ra.id,
        "claim_id": ra.claim_id,
        "risk_score": ra.risk_score,
        "risk_category": cat_key,
        "risk_level": risk_level,
        "assessment_complete": assessment_complete,
        "incomplete_reasons": incomplete_reasons,
        "amount_ratio": amount_ratio,
        "submission_delay_days": submission_delay_days,
        "category_breakdown": category_breakdown,
        "category_max_points": dict(CATEGORY_MAX_POINTS),
        "risk_factors": normalized_factors,
        "factor_breakdown": normalized_factors,
        "contradictions": contradictions,
        "missing_documents": missing_documents,
        "coverage_issues": coverage_issues,
        "recommendation": recommendation,
        "human_review_required": human_review_required,
        "explanation": ra.explanation,
        "governance_disclaimer": RISK_GOVERNANCE_DISCLAIMER,
        "created_at": ra.created_at,
    }


@router.post("/investigate", status_code=status.HTTP_200_OK)
def trigger_investigation(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role == "customer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Multi-agent AI investigation is restricted to insurance officers and investigators.",
        )

    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")

    if not claim.documents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot investigate claim without uploaded supporting documents. Please upload documents first.",
        )

    # Clean old findings before re-running
    db.query(AgentFinding).filter(AgentFinding.claim_id == claim_id).delete()
    db.commit()

    claim.status = "investigating"
    db.commit()

    try:
        execute_claim_investigation(
            claim_id=claim.id,
            category=claim.category,
            customer_name=claim.customer_name,
            claim_number=claim.claim_number,
            claim_amount=claim.claim_amount,
            estimated_damage_amount=claim.estimated_damage_amount,
            third_party_involved=bool(claim.third_party_involved),
            incident_date=str(claim.incident_date),
            incident_description=claim.incident_description,
        )
    except Exception as e:
        logger.error(f"LangGraph execution error: {e}")
        claim.status = "investigation_error"
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Investigation workflow failed: {str(e)}",
        )

    db.refresh(claim)
    findings = db.query(AgentFinding).filter(AgentFinding.claim_id == claim_id).all()
    runs = db.query(AgentRun).filter(AgentRun.claim_id == claim_id).all()
    ra = db.query(RiskAssessment).filter(RiskAssessment.claim_id == claim_id).first()
    rep = db.query(InvestigationReport).filter(InvestigationReport.claim_id == claim_id).first()
    meta = rep.anomaly_results if (rep and isinstance(rep.anomaly_results, dict)) else {}

    return {
        "status": claim.status,
        "message": "Investigation completed successfully via LangGraph 5-Agent System",
        "risk_score": ra.risk_score if ra else 0.0,
        "risk_category": ra.risk_category if ra else "low",
        "risk_level": meta.get("risk_level") or (ra.risk_category.title() if ra else "Low"),
        "assessment_complete": meta.get("assessment_complete", True),
        "human_review_required": meta.get("human_review_required", True),
        "complexity_level": claim.complexity_level or "low",
        "findings_count": len(findings),
        "agent_runs_count": len(runs),
        "recommended_action": rep.recommended_action if rep else "routine_review",
    }


@router.get("/investigation", response_model=InvestigationStatusResponse)
def get_investigation_status(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")

    runs = db.query(AgentRun).filter(AgentRun.claim_id == claim_id).order_by(AgentRun.created_at.asc()).all()
    findings = db.query(AgentFinding).filter(AgentFinding.claim_id == claim_id).all()
    ra = db.query(RiskAssessment).filter(RiskAssessment.claim_id == claim_id).first()
    rep = db.query(InvestigationReport).filter(InvestigationReport.claim_id == claim_id).first()
    meta = rep.anomaly_results if (rep and isinstance(rep.anomaly_results, dict)) else {}

    return {
        "claim_id": claim.id,
        "status": claim.status,
        "agent_runs": runs,
        "findings": findings,
        "risk_score": ra.risk_score if ra else None,
        "risk_category": ra.risk_category if ra else None,
        "risk_level": meta.get("risk_level") or (ra.risk_category.title() if ra and ra.risk_category else None),
        "assessment_complete": meta.get("assessment_complete") if ra else None,
        "human_review_required": meta.get("human_review_required") if ra else None,
        "complexity_level": claim.complexity_level or "low",
        "report": rep,
    }


@router.get("/findings", response_model=List[AgentFindingResponse])
def get_claim_findings(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return db.query(AgentFinding).filter(AgentFinding.claim_id == claim_id).all()


@router.patch("/findings/{finding_id}", response_model=AgentFindingResponse)
def update_finding_dispute(
    claim_id: int,
    finding_id: int,
    action_in: FindingActionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    finding = db.query(AgentFinding).filter(
        AgentFinding.id == finding_id,
        AgentFinding.claim_id == claim_id,
    ).first()
    if not finding:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Finding not found")

    act = action_in.action.lower().strip()
    if act == "dispute":
        finding.is_disputed = True
        finding.dispute_reason = action_in.comment or "Disputed by investigator"
        finding.is_resolved = False
    elif act == "resolve":
        finding.is_resolved = True
        finding.is_disputed = False
        finding.resolved_by_id = current_user.id
    elif act == "accept":
        finding.is_disputed = False
        finding.is_resolved = False

    db.commit()
    db.refresh(finding)

    audit = AuditLog(
        claim_id=claim_id,
        user_id=current_user.id,
        action=f"FINDING_{act.upper()}",
        entity_type="AgentFinding",
        entity_id=str(finding.id),
        details={"field": finding.field, "finding_type": finding.finding_type, "comment": action_in.comment},
    )
    db.add(audit)
    db.commit()

    return finding


@router.get("/risk-assessment", response_model=RiskAssessmentResponse)
def get_risk_assessment(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role == "customer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Internal risk assessment details are restricted to insurance officers and investigators.",
        )

    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")

    ra = db.query(RiskAssessment).filter(RiskAssessment.claim_id == claim_id).first()
    if not ra:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Risk assessment not generated yet")

    rep = db.query(InvestigationReport).filter(InvestigationReport.claim_id == claim_id).first()
    return _build_risk_assessment_response(ra, rep, claim)


@router.get("/report", response_model=InvestigationReportResponse)
def get_investigation_report(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rep = db.query(InvestigationReport).filter(InvestigationReport.claim_id == claim_id).first()
    if not rep:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation report not generated yet")
    return rep


@router.get("/report/pdf")
def download_investigation_report_pdf(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")

    if current_user.role == "customer" and claim.created_by_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    documents = db.query(Document).filter(Document.claim_id == claim_id).all()
    extracted_fields = db.query(ExtractedField).filter(ExtractedField.claim_id == claim_id).all()
    findings = db.query(AgentFinding).filter(AgentFinding.claim_id == claim_id).all()
    agent_runs = db.query(AgentRun).filter(AgentRun.claim_id == claim_id).order_by(AgentRun.created_at.asc()).all()
    risk_assessment = db.query(RiskAssessment).filter(RiskAssessment.claim_id == claim_id).first()
    report = db.query(InvestigationReport).filter(InvestigationReport.claim_id == claim_id).first()
    review_decision = db.query(ReviewDecision).filter(ReviewDecision.claim_id == claim_id).first()
    audit_logs = db.query(AuditLog).filter(AuditLog.claim_id == claim_id).order_by(AuditLog.created_at.desc()).all()

    try:
        pdf_bytes = PDFReportService.generate_pdf(
            claim=claim,
            documents=documents,
            extracted_fields=extracted_fields,
            findings=findings,
            agent_runs=agent_runs,
            risk_assessment=risk_assessment,
            report=report,
            review_decision=review_decision,
            audit_logs=audit_logs,
        )
    except Exception as e:
        logger.error(f"PDF generation error for claim #{claim_id}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to generate PDF report: {str(e)}")

    filename = f"ClaimGuard_Investigation_{claim.claim_number}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        },
    )
