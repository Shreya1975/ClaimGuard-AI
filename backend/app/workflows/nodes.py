from typing import Dict, Any
from sqlalchemy.orm import Session
from app.database.session import SessionLocal
from app.models.claim import Claim
from app.models.document import Document
from app.workflows.state import ClaimInvestigationState
from app.agents.document_agent import DocumentExtractionAgent
from app.agents.policy_agent import PolicyValidationAgent
from app.agents.evidence_agent import EvidenceVerificationAgent
from app.agents.risk_agent import RiskAssessmentAgent
from app.agents.report_agent import InvestigationReportAgent
from app.services.complexity_service import complexity_service
from app.ml.anomaly_detector import claim_anomaly_detector
from app.utils.logger import logger

def get_db_session() -> Session:
    return SessionLocal()

def document_extraction_node(state: ClaimInvestigationState) -> Dict[str, Any]:
    """Node 1: Runs Agent 1 to extract text & structured data from all uploaded documents."""
    claim_id = state["claim_id"]
    category = state["category"]
    logger.info(f"[LangGraph Node] document_extraction_node for claim #{claim_id}")
    
    db = get_db_session()
    try:
        agent = DocumentExtractionAgent(db)
        result = agent.run(claim_id, category)
        return {
            "extracted_by_doc": result.get("extracted_by_doc", {}),
            "status": "extracted"
        }
    except Exception as e:
        logger.error(f"Error in document_extraction_node: {e}")
        return {"error": str(e), "status": "extraction_error"}
    finally:
        db.close()

def policy_validation_node(state: ClaimInvestigationState) -> Dict[str, Any]:
    """Node 2: Runs Agent 2 to validate policy dates, RAG terms, deductibles, exclusions."""
    claim_id = state["claim_id"]
    extracted = state.get("extracted_by_doc", {})
    logger.info(f"[LangGraph Node] policy_validation_node for claim #{claim_id}")
    
    db = get_db_session()
    try:
        agent = PolicyValidationAgent(db)
        result = agent.run(claim_id, extracted)
        return {
            "policy_findings": result.get("findings", []),
            "retrieved_clauses": result.get("retrieved_clauses", [])
        }
    except Exception as e:
        logger.error(f"Error in policy_validation_node: {e}")
        return {"policy_findings": [], "error": str(e)}
    finally:
        db.close()

def evidence_verification_node(state: ClaimInvestigationState) -> Dict[str, Any]:
    """Node 3: Runs Agent 3 to cross-reference entities across all documents & detect anomalies."""
    claim_id = state["claim_id"]
    extracted = state.get("extracted_by_doc", {})
    logger.info(f"[LangGraph Node] evidence_verification_node for claim #{claim_id}")
    
    db = get_db_session()
    try:
        agent = EvidenceVerificationAgent(db)
        result = agent.run(claim_id, extracted)
        return {
            "evidence_findings": result.get("findings", []),
            "missing_documents": result.get("missing_documents", []),
            "is_duplicate_invoice": result.get("is_duplicate_invoice", False)
        }
    except Exception as e:
        logger.error(f"Error in evidence_verification_node: {e}")
        return {"evidence_findings": [], "missing_documents": [], "is_duplicate_invoice": False}
    finally:
        db.close()

def risk_assessment_node(state: ClaimInvestigationState) -> Dict[str, Any]:
    """
    Node 4: Evaluates ML Isolation Forest anomaly detector, runs Claim Complexity classification,
    and runs Agent 4 to evaluate weighted risk score.
    """
    claim_id = state["claim_id"]
    all_findings = state.get("policy_findings", []) + state.get("evidence_findings", [])
    missing_docs = state.get("missing_documents", [])
    is_dup = state.get("is_duplicate_invoice", False)
    logger.info(f"[LangGraph Node] risk_assessment_node for claim #{claim_id}")
    
    db = get_db_session()
    try:
        claim = db.query(Claim).filter(Claim.id == claim_id).first()
        doc_count = db.query(Document).filter(Document.claim_id == claim_id).count()

        # 1. Run Machine Learning Anomaly Detector (Isolation Forest)
        claim_ml_input = {
            "claim_amount": claim.claim_amount if claim else state.get("claim_amount", 0.0),
            "estimated_damage_amount": claim.estimated_damage_amount if claim and claim.estimated_damage_amount else state.get("estimated_damage_amount", state.get("claim_amount", 0.0)),
            "incident_date": claim.incident_date if claim else state.get("incident_date"),
            "created_at": claim.created_at if claim else None,
            "category": state.get("category", "motor"),
            "third_party_involved": claim.third_party_involved if claim else state.get("third_party_involved", False),
            "documents": [1] * doc_count,
            "missing_documents": missing_docs,
            "inconsistencies": [f for f in all_findings if f.get("status") == "inconsistent"],
            "high_severity_findings": [f for f in all_findings if f.get("severity") == "high"]
        }
        ml_result = claim_anomaly_detector.predict(claim_ml_input)

        # 2. Evaluate Claim Complexity Classification
        complexity_eval = complexity_service.evaluate_complexity(
            claim_amount=claim.claim_amount if claim else state.get("claim_amount", 0.0),
            category=state.get("category", "motor"),
            document_count=doc_count,
            inconsistencies=all_findings,
            missing_documents=missing_docs,
            third_party_involved=claim.third_party_involved if claim else state.get("third_party_involved", False),
            policy_exclusions_triggered=any(f.get("finding_type") == "coverage_exclusion" for f in all_findings)
        )

        # Update claim model with ML anomaly and complexity metrics
        if claim:
            claim.complexity_level = complexity_eval["complexity_level"]
            claim.complexity_reasons = complexity_eval["reasons"]
            claim.ml_anomaly_score = ml_result["anomaly_score"]
            claim.ml_is_anomaly = ml_result["is_anomaly"]
            claim.ml_anomaly_explanation = ml_result
            db.commit()

        # 3. Run Agent 4 (Risk Assessment Agent)
        agent = RiskAssessmentAgent(db)
        result = agent.run(claim_id, all_findings, missing_docs, is_dup, ml_result)

        return {
            "risk_score": result.get("risk_score", 0.0),
            "risk_category": result.get("risk_category", "low"),
            "factor_breakdown": result.get("factor_breakdown", []),
            "risk_explanation": result.get("explanation", ""),
            "complexity_level": complexity_eval["complexity_level"],
            "complexity_reasons": complexity_eval["reasons"],
            "ml_anomaly_result": ml_result
        }
    except Exception as e:
        logger.error(f"Error in risk_assessment_node: {e}")
        return {
            "risk_score": 0.0,
            "risk_category": "low",
            "factor_breakdown": [],
            "risk_explanation": f"Error: {e}",
            "complexity_level": "low",
            "complexity_reasons": [],
            "ml_anomaly_result": {}
        }
    finally:
        db.close()

def investigation_report_node(state: ClaimInvestigationState) -> Dict[str, Any]:
    """Node 5: Runs Agent 5 to formulate final investigation dossier and recommendations."""
    claim_id = state["claim_id"]
    logger.info(f"[LangGraph Node] investigation_report_node for claim #{claim_id}")
    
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
            anomaly_results={
                "rule_based_findings_count": len(state.get("evidence_findings", [])),
                "ml_anomaly_detector": state.get("ml_anomaly_result", {})
            }
        )
        report_data = result.get("report", {})
        
        # In accordance with HITL governance, always transition to human review
        return {
            "investigation_report": report_data,
            "requires_human_review": True,
            "status": "review_required"
        }
    except Exception as e:
        logger.error(f"Error in investigation_report_node: {e}")
        return {"error": str(e), "status": "report_generation_error"}
    finally:
        db.close()
