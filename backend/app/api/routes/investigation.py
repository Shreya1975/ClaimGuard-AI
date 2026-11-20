from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.claim import Claim
from app.models.agent_finding import AgentFinding
from app.models.agent_run import AgentRun
from app.models.risk_assessment import RiskAssessment
from app.models.investigation_report import InvestigationReport
from app.schemas.investigation import (
    AgentFindingResponse,
    AgentRunResponse,
    InvestigationReportResponse,
    InvestigationStatusResponse
)
from app.schemas.risk import RiskAssessmentResponse
from app.workflows.graph import execute_claim_investigation
from app.api.deps import get_current_user
from app.models.user import User
from app.utils.logger import logger

router = APIRouter(prefix="/claims/{claim_id}", tags=["Investigation"])

@router.post("/investigate", status_code=status.HTTP_200_OK)
def trigger_investigation(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")

    if not claim.documents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot investigate claim without uploaded supporting documents. Please upload documents first."
        )

    # Clean old findings & reports before re-running
    db.query(AgentFinding).filter(AgentFinding.claim_id == claim_id).delete()
    db.commit()

    claim.status = "investigating"
    db.commit()

    # Execute LangGraph Multi-Agent Workflow synchronously for deterministic return, or background
    try:
        final_state = execute_claim_investigation(
            claim_id=claim.id,
            category=claim.category,
            customer_name=claim.customer_name,
            claim_number=claim.claim_number,
            claim_amount=claim.claim_amount,
            incident_date=str(claim.incident_date),
            incident_description=claim.incident_description
        )
    except Exception as e:
        logger.error(f"LangGraph execution error: {e}")
        claim.status = "investigation_error"
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Investigation workflow failed: {str(e)}"
        )

    # Fetch updated claim, findings, risk assessment, report
    db.refresh(claim)
    findings = db.query(AgentFinding).filter(AgentFinding.claim_id == claim_id).all()
    runs = db.query(AgentRun).filter(AgentRun.claim_id == claim_id).all()
    ra = db.query(RiskAssessment).filter(RiskAssessment.claim_id == claim_id).first()
    rep = db.query(InvestigationReport).filter(InvestigationReport.claim_id == claim_id).first()

    return {
        "status": claim.status,
        "message": "Investigation completed successfully via LangGraph Multi-Agent System",
        "risk_score": ra.risk_score if ra else 0.0,
        "risk_category": ra.risk_category if ra else "low",
        "findings_count": len(findings),
        "agent_runs_count": len(runs),
        "recommended_action": rep.recommended_action if rep else "routine_review"
    }

@router.get("/investigation", response_model=InvestigationStatusResponse)
def get_investigation_status(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")

    runs = db.query(AgentRun).filter(AgentRun.claim_id == claim_id).order_by(AgentRun.created_at.asc()).all()
    findings = db.query(AgentFinding).filter(AgentFinding.claim_id == claim_id).all()
    ra = db.query(RiskAssessment).filter(RiskAssessment.claim_id == claim_id).first()
    rep = db.query(InvestigationReport).filter(InvestigationReport.claim_id == claim_id).first()

    return {
        "claim_id": claim.id,
        "status": claim.status,
        "agent_runs": runs,
        "findings": findings,
        "risk_score": ra.risk_score if ra else None,
        "risk_category": ra.risk_category if ra else None,
        "report": rep
    }

@router.get("/findings", response_model=List[AgentFindingResponse])
def get_claim_findings(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    findings = db.query(AgentFinding).filter(AgentFinding.claim_id == claim_id).all()
    return findings

@router.get("/risk-assessment", response_model=RiskAssessmentResponse)
def get_risk_assessment(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    ra = db.query(RiskAssessment).filter(RiskAssessment.claim_id == claim_id).first()
    if not ra:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Risk assessment not generated yet")
    return ra

@router.get("/report", response_model=InvestigationReportResponse)
def get_investigation_report(
    claim_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    rep = db.query(InvestigationReport).filter(InvestigationReport.claim_id == claim_id).first()
    if not rep:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation report not generated yet")
    return rep
