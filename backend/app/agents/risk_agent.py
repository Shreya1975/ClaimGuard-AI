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
    Agent 4: Explainable Risk Assessment Agent.
    Uses a deterministic, severity-based weighted risk scoring system (0-100 scale)
    across 5 categories: Financial (30), Contradictions (30), Missing Docs (20),
    Submission Delay (10), and Identity Inconsistencies (10).

    Strictly functions as an investigation-priority indicator, never a fraud
    probability or automated adjudication decision.
    """
    def __init__(self, db: Session):
        self.db = db
        self.agent_name = "Explainable Risk Assessment Agent"

    def run(
        self,
        claim_id: int,
        all_findings: List[Dict[str, Any]],
        missing_documents: List[str],
        is_duplicate_invoice: bool = False,
        estimated_repair_amount: Optional[float] = None,
        additional_covered_expenses: float = 0.0,
        fir_applicable: Optional[bool] = None,
        policy_findings: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        start_time = time.time()
        logger.info(f"[{self.agent_name}] Computing explainable risk assessment for Claim ID: {claim_id}")

        claim = self.db.query(Claim).filter(Claim.id == claim_id).first()

        # Resolve baseline estimated repair amount from claim or extracted estimate doc
        est_amount = estimated_repair_amount
        if est_amount is None and claim is not None:
            est_amount = claim.estimated_damage_amount

        details = claim.details if (claim and isinstance(claim.details, dict)) else {}
        extra_expenses = additional_covered_expenses or details.get("additional_covered_expenses", 0.0)

        assessment = risk_service.evaluate_risk(
            findings=all_findings,
            missing_documents=missing_documents,
            category=claim.category if claim else "motor",
            claimed_amount=claim.claim_amount if claim else None,
            estimated_repair_amount=est_amount,
            additional_covered_expenses=extra_expenses,
            incident_date=claim.incident_date if claim else None,
            submission_date=claim.created_at if claim else None,
            third_party_involved=bool(claim.third_party_involved) if claim else False,
            fir_applicable=fir_applicable,
            is_duplicate_invoice=is_duplicate_invoice,
            incident_description=claim.incident_description if claim else "",
            policy_findings=policy_findings,
        )

        score = float(assessment["risk_score"])
        category = assessment["risk_category"]
        factors = assessment["risk_factors"]
        explanation = assessment["explanation"]

        # Persist or update RiskAssessment in DB (backward-compatible schema)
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
                explanation=explanation,
            )
            self.db.add(new_ra)

        duration_ms = int((time.time() - start_time) * 1000)
        agent_run = AgentRun(
            claim_id=claim_id,
            agent_name=self.agent_name,
            status="completed",
            execution_time_ms=duration_ms,
            logs=[{
                "step": "explainable_risk_calculated",
                "score": assessment["risk_score"],
                "risk_level": assessment["risk_level"],
                "assessment_complete": assessment["assessment_complete"],
                "category_breakdown": assessment["category_breakdown"],
                "factors": len(factors),
            }],
        )
        self.db.add(agent_run)

        audit = AuditLog(
            claim_id=claim_id,
            action="RISK_ASSESSED",
            entity_type="RiskAssessment",
            details={
                "score": assessment["risk_score"],
                "risk_level": assessment["risk_level"],
                "category": category,
                "assessment_complete": assessment["assessment_complete"],
                "category_breakdown": assessment["category_breakdown"],
                "human_review_required": assessment["human_review_required"],
                "factors_count": len(factors),
            },
        )
        self.db.add(audit)
        self.db.commit()

        logger.info(
            f"[{self.agent_name}] Completed in {duration_ms}ms. "
            f"Score: {assessment['risk_score']}/100 ({assessment['risk_level']}). "
            f"Complete: {assessment['assessment_complete']}."
        )
        return {
            "status": "success",
            **assessment,
        }
