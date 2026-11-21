from typing import Dict, Any, Optional
from langgraph.graph import StateGraph, START, END
from app.workflows.state import ClaimInvestigationState
from app.workflows.nodes import (
    document_extraction_node,
    policy_validation_node,
    evidence_verification_node,
    risk_assessment_node,
    investigation_report_node
)
from app.utils.logger import logger

def should_pause_for_human(state: ClaimInvestigationState) -> str:
    """
    Conditional routing edge.
    Evaluates whether the claim needs human officer review or can conclude routine processing.
    """
    if state.get("requires_human_review", False):
        logger.info(f"Claim #{state['claim_id']} requires human officer approval. Pausing graph execution.")
        return "human_review"
    logger.info(f"Claim #{state['claim_id']} is low-risk routine. Completing workflow.")
    return "complete"

def create_claim_investigation_graph():
    """
    Builds and compiles the ClaimGuard AI multi-agent LangGraph workflow.
    """
    workflow = StateGraph(ClaimInvestigationState)

    # 1. Register agent nodes
    workflow.add_node("extract_documents", document_extraction_node)
    workflow.add_node("validate_policy", policy_validation_node)
    workflow.add_node("verify_evidence", evidence_verification_node)
    workflow.add_node("assess_risk", risk_assessment_node)
    workflow.add_node("generate_report", investigation_report_node)

    # 2. Add edges
    # START -> Document Extraction
    workflow.add_edge(START, "extract_documents")

    # Document Extraction -> Parallel branch (Policy Validation & Evidence Verification)
    workflow.add_edge("extract_documents", "validate_policy")
    workflow.add_edge("extract_documents", "verify_evidence")

    # Both parallel nodes converge into Risk Assessment
    workflow.add_edge("validate_policy", "assess_risk")
    workflow.add_edge("verify_evidence", "assess_risk")

    # Risk Assessment -> Final Investigation Report
    workflow.add_edge("assess_risk", "generate_report")

    # Conditional human review routing
    workflow.add_conditional_edges(
        "generate_report",
        should_pause_for_human,
        {
            "human_review": END,
            "complete": END
        }
    )

    app = workflow.compile()
    return app

# Singleton compiled graph
claim_graph = create_claim_investigation_graph()

def execute_claim_investigation(
    claim_id: int,
    category: str,
    customer_name: str,
    claim_number: str,
    claim_amount: float,
    incident_date: str,
    incident_description: str
) -> Dict[str, Any]:
    """
    Convenience function to run the LangGraph workflow for a specific claim.
    """
    initial_state: ClaimInvestigationState = {
        "claim_id": claim_id,
        "category": category,
        "customer_name": customer_name,
        "claim_number": claim_number,
        "claim_amount": claim_amount,
        "estimated_damage_amount": claim_amount,
        "incident_date": incident_date,
        "incident_description": incident_description,
        "third_party_involved": False,
        "extracted_by_doc": {},
        "policy_findings": [],
        "evidence_findings": [],
        "missing_documents": [],
        "is_duplicate_invoice": False,
        "retrieved_clauses": [],
        "complexity_level": "low",
        "complexity_reasons": [],
        "ml_anomaly_result": {},
        "risk_score": 0.0,
        "risk_category": "low",
        "factor_breakdown": [],
        "risk_explanation": "",
        "investigation_report": None,
        "status": "started",
        "requires_human_review": False,
        "human_decision": None,
        "error": None
    }

    logger.info(f"Invoking LangGraph for Claim #{claim_id} ({category})")
    final_state = claim_graph.invoke(initial_state)
    return final_state
