import os
import time
from typing import Dict, Any
from sqlalchemy.orm import Session
from app.database.session import SessionLocal
from app.models.claim import Claim
from app.models.document import Document
from app.models.agent_run import AgentRun
from app.workflows.state import ClaimInvestigationState
from app.agents.document_agent import DocumentExtractionAgent
from app.agents.policy_agent import PolicyValidationAgent
from app.agents.evidence_agent import EvidenceVerificationAgent
from app.agents.risk_agent import RiskAssessmentAgent
from app.agents.report_agent import InvestigationReportAgent
from app.services.complexity_service import complexity_service
from app.core.metrics import (
    agent_executions_total,
    agent_execution_duration_seconds,
    agent_errors_total,
)
from app.utils.logger import logger


def get_db_session() -> Session:
    if os.getenv("ENVIRONMENT") == "test":
        try:
            from tests.conftest import TestingSessionLocal
            return TestingSessionLocal()
        except Exception:
            pass
    return SessionLocal()


def record_agent_metrics(
    agent_name: str,
    status: str,
    duration_sec: float,
    error_msg: str = None,
    claim_id: int = None,
    db: Session = None,
):
    """
    AIOps Monitoring: Records agent execution success/failure, latency histogram,
    and failure counters for Prometheus and Grafana dashboards.
    """
    try:
        agent_executions_total.labels(agent_name=agent_name, status=status).inc()
        agent_execution_duration_seconds.labels(agent_name=agent_name).observe(duration_sec)
        if status == "failure":
            agent_errors_total.labels(agent_name=agent_name).inc()
            if db and claim_id:
                failed_run = AgentRun(
                    claim_id=claim_id,
                    agent_name=agent_name,
                    status="failed",
                    execution_time_ms=int(duration_sec * 1000),
                    logs=[{"error": error_msg or "Unknown error"}],
                )
                db.add(failed_run)
                db.commit()
    except Exception as me:
        logger.warning(f"Could not record agent metric for {agent_name}: {me}")


def document_extraction_node(state: ClaimInvestigationState) -> Dict[str, Any]:
    """Node 1: Runs Agent 1 to extract text & structured data from all uploaded documents."""
    claim_id = state["claim_id"]
    category = state["category"]
    agent_name = "Document Extraction Agent"
    logger.info(f"[LangGraph Node] document_extraction_node for claim #{claim_id}")

    start_time = time.time()
    db = get_db_session()
    try:
        agent = DocumentExtractionAgent(db)
        result = agent.run(claim_id, category)
        duration = time.time() - start_time
        record_agent_metrics(agent_name, "success", duration)
        return {
            "extracted_by_doc": result.get("extracted_by_doc", {}),
            "status": "extracted",
        }
    except Exception as e:
        duration = time.time() - start_time
        logger.error(f"Error in document_extraction_node: {e}")
        record_agent_metrics(agent_name, "failure", duration, error_msg=str(e), claim_id=claim_id, db=db)
        return {"error": str(e), "status": "extraction_error"}
    finally:
        db.close()


def policy_validation_node(state: ClaimInvestigationState) -> Dict[str, Any]:
    """Node 2: Runs Agent 2 to validate policy dates, RAG terms, deductibles, exclusions."""
    claim_id = state["claim_id"]
    extracted = state.get("extracted_by_doc", {})
    agent_name = "Policy Validation Agent"
    logger.info(f"[LangGraph Node] policy_validation_node for claim #{claim_id}")

    start_time = time.time()
    db = get_db_session()
    try:
        agent = PolicyValidationAgent(db)
        result = agent.run(claim_id, extracted)
        duration = time.time() - start_time
        record_agent_metrics(agent_name, "success", duration)
        return {
            "policy_findings": result.get("findings", []),
            "retrieved_clauses": result.get("retrieved_clauses", []),
        }
    except Exception as e:
        duration = time.time() - start_time
        logger.error(f"Error in policy_validation_node: {e}")
        record_agent_metrics(agent_name, "failure", duration, error_msg=str(e), claim_id=claim_id, db=db)
        return {"policy_findings": [], "error": str(e)}
    finally:
        db.close()


def evidence_verification_node(state: ClaimInvestigationState) -> Dict[str, Any]:
    """Node 3: Runs Agent 3 to cross-reference entities across claim & supporting documents."""
    claim_id = state["claim_id"]
    extracted = state.get("extracted_by_doc", {})
    agent_name = "Cross-Document Consistency Agent"
    logger.info(f"[LangGraph Node] evidence_verification_node for claim #{claim_id}")

    start_time = time.time()
    db = get_db_session()
    try:
        agent = EvidenceVerificationAgent(db)
        result = agent.run(claim_id, extracted)
        duration = time.time() - start_time
        record_agent_metrics(agent_name, "success", duration)
        return {
            "evidence_findings": result.get("findings", []),
            "missing_documents": result.get("missing_documents", []),
            "is_duplicate_invoice": result.get("is_duplicate_invoice", False),
            "fir_applicable": result.get("fir_applicable"),
        }
    except Exception as e:
        duration = time.time() - start_time
        logger.error(f"Error in evidence_verification_node: {e}")
        record_agent_metrics(agent_name, "failure", duration, error_msg=str(e), claim_id=claim_id, db=db)
        return {"evidence_findings": [], "missing_documents": [], "is_duplicate_invoice": False}
    finally:
        db.close()


def risk_assessment_node(state: ClaimInvestigationState) -> Dict[str, Any]:
    """
    Node 4: Runs Claim Complexity classification and Agent 4 (Explainable Risk Assessment Agent)
    using deterministic severity-based weighted scoring (0-100).
    """
    claim_id = state["claim_id"]
    policy_findings = state.get("policy_findings", [])
    evidence_findings = state.get("evidence_findings", [])
    all_findings = policy_findings + evidence_findings
    missing_docs = state.get("missing_documents", [])
    is_dup = state.get("is_duplicate_invoice", False)
    fir_applicable = state.get("fir_applicable")
    agent_name = "Explainable Risk Assessment Agent"
    logger.info(f"[LangGraph Node] risk_assessment_node for claim #{claim_id}")

    start_time = time.time()
    db = get_db_session()
    try:
        claim = db.query(Claim).filter(Claim.id == claim_id).first()
        doc_count = db.query(Document).filter(Document.claim_id == claim_id).count()

        # Resolve baseline estimated repair amount (prefer stored FNOL estimate, else extracted repair_estimate)
        extracted = state.get("extracted_by_doc", {})
        est_doc = extracted.get("repair_estimate", {}) if isinstance(extracted, dict) else {}
        est_doc_amt = (
            est_doc.get("repair_estimate")
            or est_doc.get("estimate_amount")
            or est_doc.get("estimated_damage_amount")
        )
        if claim and claim.estimated_damage_amount is not None:
            est_val = claim.estimated_damage_amount
        elif est_doc_amt is not None:
            est_val = est_doc_amt
        else:
            est_val = state.get("estimated_damage_amount")

        # 1. Evaluate Claim Complexity Classification
        complexity_eval = complexity_service.evaluate_complexity(
            claim_amount=claim.claim_amount if claim else state.get("claim_amount", 0.0),
            category=state.get("category", "motor"),
            document_count=doc_count,
            inconsistencies=all_findings,
            missing_documents=missing_docs,
            third_party_involved=claim.third_party_involved if claim else state.get("third_party_involved", False),
            policy_exclusions_triggered=any(
                f.get("finding_type") in {"policy_exclusion", "coverage_exclusion"} for f in all_findings
            ),
        )

        # Persist complexity and clear any stale legacy ML flags on re-investigated claims
        if claim:
            claim.complexity_level = complexity_eval["complexity_level"]
            claim.complexity_reasons = complexity_eval["reasons"]
            claim.ml_anomaly_score = None
            claim.ml_is_anomaly = False
            claim.ml_anomaly_explanation = {}
            db.commit()

        # 2. Run Agent 4 (Explainable Risk Assessment Agent)
        agent = RiskAssessmentAgent(db)
        result = agent.run(
            claim_id=claim_id,
            all_findings=evidence_findings,
            missing_documents=missing_docs,
            is_duplicate_invoice=is_dup,
            estimated_repair_amount=est_val,
            fir_applicable=fir_applicable,
            policy_findings=policy_findings,
        )

        duration = time.time() - start_time
        record_agent_metrics(agent_name, "success", duration)

        risk_details = {
            "risk_score": result.get("risk_score", 0),
            "risk_level": result.get("risk_level", "Low"),
            "risk_category": result.get("risk_category", "low"),
            "assessment_complete": result.get("assessment_complete", True),
            "incomplete_reasons": result.get("incomplete_reasons", []),
            "amount_ratio": result.get("amount_ratio"),
            "submission_delay_days": result.get("submission_delay_days"),
            "category_breakdown": result.get("category_breakdown", {}),
            "category_max_points": result.get("category_max_points", {}),
            "risk_factors": result.get("risk_factors", []),
            "contradictions": result.get("contradictions", []),
            "missing_documents": result.get("missing_documents", missing_docs),
            "coverage_issues": result.get("coverage_issues", []),
            "recommendation": result.get("recommendation", "Routine claim review"),
            "human_review_required": result.get("human_review_required", False),
            "governance_disclaimer": result.get("governance_disclaimer", ""),
        }

        return {
            "risk_score": float(result.get("risk_score", 0)),
            "risk_category": result.get("risk_category", "low"),
            "risk_level": result.get("risk_level", "Low"),
            "assessment_complete": result.get("assessment_complete", True),
            "amount_ratio": result.get("amount_ratio"),
            "submission_delay_days": result.get("submission_delay_days"),
            "category_breakdown": result.get("category_breakdown", {}),
            "factor_breakdown": result.get("risk_factors", []),
            "risk_explanation": result.get("explanation", ""),
            "risk_recommendation": result.get("recommendation", "Routine claim review"),
            "human_review_required": result.get("human_review_required", False),
            "risk_assessment_details": risk_details,
            "complexity_level": complexity_eval["complexity_level"],
            "complexity_reasons": complexity_eval["reasons"],
        }
    except Exception as e:
        duration = time.time() - start_time
        logger.error(f"Error in risk_assessment_node: {e}")
        record_agent_metrics(agent_name, "failure", duration, error_msg=str(e), claim_id=claim_id, db=db)
        return {
            "risk_score": 0.0,
            "risk_category": "low",
            "risk_level": "Low",
            "assessment_complete": False,
            "factor_breakdown": [],
            "category_breakdown": {},
            "risk_explanation": f"Risk assessment incomplete due to error: {e}",
            "risk_recommendation": "Manual verification required",
            "human_review_required": True,
            "risk_assessment_details": {},
            "complexity_level": "low",
            "complexity_reasons": [],
        }
    finally:
        db.close()


def investigation_report_node(state: ClaimInvestigationState) -> Dict[str, Any]:
    """Node 5: Runs Agent 5 to formulate final explainable investigation dossier and recommendations."""
    claim_id = state["claim_id"]
    agent_name = "Investigation Reporting Agent"
    logger.info(f"[LangGraph Node] investigation_report_node for claim #{claim_id}")

    start_time = time.time()
    db = get_db_session()
    try:
        agent = InvestigationReportAgent(db)
        result = agent.run(
            claim_id=claim_id,
            policy_findings=state.get("policy_findings", []),
            evidence_findings=state.get("evidence_findings", []),
            risk_score=state.get("risk_score", 0.0),
            risk_category=state.get("risk_category", "low"),
            missing_documents=state.get("missing_documents", []),
            factor_breakdown=state.get("factor_breakdown", []),
            complexity_level=state.get("complexity_level", "low"),
            complexity_reasons=state.get("complexity_reasons", []),
            risk_details=state.get("risk_assessment_details", {}),
            extracted_by_doc=state.get("extracted_by_doc", {}),
        )
        report_data = result.get("report", {})
        duration = time.time() - start_time
        record_agent_metrics(agent_name, "success", duration)

        # HITL governance: always route to human officer review
        return {
            "investigation_report": report_data,
            "requires_human_review": True,
            "status": "review_required",
        }
    except Exception as e:
        duration = time.time() - start_time
        logger.error(f"Error in investigation_report_node: {e}")
        record_agent_metrics(agent_name, "failure", duration, error_msg=str(e), claim_id=claim_id, db=db)
        return {"error": str(e), "status": "report_generation_error"}
    finally:
        db.close()
