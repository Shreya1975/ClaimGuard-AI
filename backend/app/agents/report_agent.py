import time
from typing import Dict, List, Any, Optional
from sqlalchemy.orm import Session

from app.models.claim import Claim
from app.models.investigation_report import InvestigationReport
from app.models.agent_run import AgentRun
from app.models.audit_log import AuditLog
from app.services.report_service import report_service
from app.utils.logger import logger


class InvestigationReportAgent:
    """
    Agent 5: Investigation Reporting Agent.
    Synthesizes outputs from all 4 upstream agents into an explainable,
    evidence-backed investigation report with actionable recommendations.
    Strictly prevents automated claim rejection or binding decisions.
    """
    def __init__(self, db: Session):
        self.db = db
        self.agent_name = "Investigation Reporting Agent"

    def run(
        self,
        claim_id: int,
        policy_findings: List[Dict[str, Any]],
        evidence_findings: List[Dict[str, Any]],
        risk_score: float,
        risk_category: str,
        missing_documents: List[str],
        factor_breakdown: List[Dict[str, Any]],
        complexity_level: str = "low",
        complexity_reasons: Optional[List[str]] = None,
        risk_details: Optional[Dict[str, Any]] = None,
        extracted_by_doc: Optional[Dict[str, Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        start_time = time.time()
        logger.info(f"[{self.agent_name}] Generating investigation dossier for Claim ID: {claim_id}")

        claim = self.db.query(Claim).filter(Claim.id == claim_id).first()
        if not claim:
            return {"status": "error", "message": "Claim not found"}

        complexity_reasons = complexity_reasons or []
        risk_details = risk_details or {}

        report_data = report_service.generate_investigation_report(
            claim_number=claim.claim_number,
            category=claim.category,
            customer_name=claim.customer_name,
            claim_amount=claim.claim_amount,
            policy_findings=policy_findings,
            evidence_findings=evidence_findings,
            risk_score=risk_score,
            risk_category=risk_category,
            missing_documents=missing_documents,
            factor_breakdown=factor_breakdown,
            complexity_level=complexity_level,
            complexity_reasons=complexity_reasons,
            risk_details=risk_details,
            extracted_by_doc=extracted_by_doc,
        )

        # Update or create InvestigationReport record
        existing_rep = self.db.query(InvestigationReport).filter(InvestigationReport.claim_id == claim_id).first()
        if existing_rep:
            existing_rep.executive_summary = report_data["executive_summary"]
            existing_rep.policy_verdict = report_data["policy_verdict"]
            existing_rep.evidence_verdict = report_data["evidence_verdict"]
            existing_rep.risk_verdict = report_data["risk_verdict"]
            existing_rep.recommended_action = report_data["recommended_action"]
            existing_rep.complexity_level = complexity_level
            existing_rep.complexity_reasons = complexity_reasons
            existing_rep.anomaly_results = report_data["anomaly_results"]
            existing_rep.missing_documents = report_data["missing_documents"]
            existing_rep.key_findings_summary = report_data["key_findings_summary"]
        else:
            new_rep = InvestigationReport(
                claim_id=claim_id,
                executive_summary=report_data["executive_summary"],
                policy_verdict=report_data["policy_verdict"],
                evidence_verdict=report_data["evidence_verdict"],
                risk_verdict=report_data["risk_verdict"],
                recommended_action=report_data["recommended_action"],
                complexity_level=complexity_level,
                complexity_reasons=complexity_reasons,
                anomaly_results=report_data["anomaly_results"],
                missing_documents=report_data["missing_documents"],
                key_findings_summary=report_data["key_findings_summary"],
            )
            self.db.add(new_rep)

        # Always route to human officer review queue per HITL governance
        claim.status = "review_required"

        duration_ms = int((time.time() - start_time) * 1000)
        agent_run = AgentRun(
            claim_id=claim_id,
            agent_name=self.agent_name,
            status="completed",
            execution_time_ms=duration_ms,
            logs=[{"step": "report_synthesized", "recommendation": report_data["recommended_action"]}],
        )
        self.db.add(agent_run)

        audit = AuditLog(
            claim_id=claim_id,
            action="REPORT_GENERATED",
            entity_type="InvestigationReport",
            details={
                "recommended_action": report_data["recommended_action"],
                "risk_category": risk_category,
                "risk_score": risk_score,
                "complexity_level": complexity_level,
            },
        )
        self.db.add(audit)
        self.db.commit()

        logger.info(f"[{self.agent_name}] Dossier generated in {duration_ms}ms. Next Action: {report_data['recommended_action']}.")
        return {
            "status": "success",
            "report": report_data,
        }
