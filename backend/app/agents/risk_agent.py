import time
from typing import Dict, List, Any, Optional
from sqlalchemy.orm import Session

from app.models.claim import Claim
from app.models.risk_assessment import RiskAssessment
from app.models.agent_run import AgentRun
from app.models.audit_log import AuditLog
from app.services.risk_service import risk_service
from app.utils.logger import logger

class RiskAssessmentAgent:
    """
    Agent 4: Risk Assessment Agent.
    Combines rule-based weighted risk calculation with ML anomaly signals.
    Produces normalized 0-100 risk score and Low/Medium/High category.
    Strictly functions as an investigation-priority indicator.
    """
    def __init__(self, db: Session):
        self.db = db
        self.agent_name = "Risk Assessment Agent"

    def run(
        self,
        claim_id: int,
        all_findings: List[Dict[str, Any]],
        missing_documents: List[str],
        is_duplicate_invoice: bool = False,
        ml_anomaly_result: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        start_time = time.time()
        logger.info(f"[{self.agent_name}] Computing risk assessment for Claim ID: {claim_id}")

        score, category, factors, explanation = risk_service.calculate_risk_score(
            all_findings, missing_documents, is_duplicate_invoice, ml_anomaly_result
        )

        # Update or create RiskAssessment in DB
        existing_ra = self.db.query(RiskAssessment).filter(RiskAssessment.claim_id == claim_id).first()
        if existing_ra:
            existing_ra.risk_score = score
            existing_ra.risk_category = category
            existing_ra.factor_breakdown = factors
            existing_ra.explanation = explanation
        else:
            new_ra = RiskAssessment(
                claim_id=claim_id,
                risk_score=score,
                risk_category=category,
                factor_breakdown=factors,
                explanation=explanation
            )
            self.db.add(new_ra)

        duration_ms = int((time.time() - start_time) * 1000)
        agent_run = AgentRun(
            claim_id=claim_id,
            agent_name=self.agent_name,
            status="completed",
            execution_time_ms=duration_ms,
            logs=[{"step": "risk_calculated", "score": score, "category": category, "factors": len(factors)}]
        )
        self.db.add(agent_run)

        audit = AuditLog(
            claim_id=claim_id,
            action="RISK_ASSESSED",
            entity_type="RiskAssessment",
            details={"score": score, "category": category, "factors_count": len(factors)}
        )
        self.db.add(audit)
        self.db.commit()

        logger.info(f"[{self.agent_name}] Completed in {duration_ms}ms. Score: {score}/100 ({category}).")
        return {
            "status": "success",
            "risk_score": score,
            "risk_category": category,
            "factor_breakdown": factors,
            "explanation": explanation
        }
