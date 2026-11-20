from typing import Dict, Any
from sqlalchemy.orm import Session
from app.database.session import SessionLocal
from app.workflows.state import ClaimInvestigationState
from app.agents.document_agent import DocumentExtractionAgent
from app.agents.policy_agent import PolicyValidationAgent
from app.agents.evidence_agent import EvidenceVerificationAgent
from app.agents.risk_agent import RiskAssessmentAgent
from app.agents.report_agent import InvestigationReportAgent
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
    """Node 4: Runs Agent 4 to evaluate weighted risk score and factor breakdown."""
    claim_id = state["claim_id"]
    all_findings = state.get("policy_findings", []) + state.get("evidence_findings", [])
    missing_docs = state.get("missing_documents", [])
    is_dup = state.get("is_duplicate_invoice", False)
    logger.info(f"[LangGraph Node] risk_assessment_node for claim #{claim_id}")
    
    db = get_db_session()
    try:
        agent = RiskAssessmentAgent(db)
        result = agent.run(claim_id, all_findings, missing_docs, is_dup)
        return {
            "risk_score": result.get("risk_score", 0.0),
            "risk_category": result.get("risk_category", "low"),
            "factor_breakdown": result.get("factor_breakdown", []),
            "risk_explanation": result.get("explanation", "")
        }
    except Exception as e:
        logger.error(f"Error in risk_assessment_node: {e}")
        return {"risk_score": 0.0, "risk_category": "low", "factor_breakdown": [], "risk_explanation": "Error"}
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
            factor_breakdown=state.get("factor_breakdown", [])
        )
        report_data = result.get("report", {})
        rec = report_data.get("recommended_action", "routine_review")
        requires_review = rec != "routine_review" or state.get("risk_category") in ["medium", "high"]
        
        return {
            "investigation_report": report_data,
            "requires_human_review": requires_review,
            "status": "review_required" if requires_review else "completed"
        }
    except Exception as e:
        logger.error(f"Error in investigation_report_node: {e}")
        return {"error": str(e), "status": "report_generation_error"}
    finally:
        db.close()
