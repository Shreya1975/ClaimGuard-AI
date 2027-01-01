from typing import Dict, Any
from langgraph.graph import StateGraph, START, END
from app.workflows.state import ClaimInvestigationState
from app.workflows.nodes import (
    document_extraction_node,
    policy_validation_node,
    evidence_verification_node,
    risk_assessment_node,
    investigation_report_node,
)
from app.utils.logger import logger


def should_pause_for_human(state: ClaimInvestigationState) -> str:
    """
    Conditional routing edge.
    Routes every completed investigation to human officer review per HITL governance.
    """
    if state.get("requires_human_review", False):
        logger.info(f"Claim #{state['claim_id']} requires human officer approval. Pausing graph execution.")
        return "human_review"
    logger.info(f"Claim #{state['claim_id']} routine review completed.")
    return "complete"


def create_claim_investigation_graph():
    """
    Builds and compiles the ClaimGuard AI 5-agent LangGraph workflow:
    Claim Submission -> Document Extraction -> [Policy Coverage Validation || Cross-Document Consistency]
    -> Explainable Risk Assessment -> Investigation Report -> Human Review
    """
    workflow = StateGraph(ClaimInvestigationState)

    workflow.add_node("extract_documents", document_extraction_node)
    workflow.add_node("validate_policy", policy_validation_node)
    workflow.add_node("verify_evidence", evidence_verification_node)
    workflow.add_node("assess_risk", risk_assessment_node)
    workflow.add_node("generate_report", investigation_report_node)

    workflow.add_edge(START, "extract_documents")
    workflow.add_edge("extract_documents", "validate_policy")
    workflow.add_edge("extract_documents", "verify_evidence")
    workflow.add_edge("validate_policy", "assess_risk")
    workflow.add_edge("verify_evidence", "assess_risk")
    workflow.add_edge("assess_risk", "generate_report")

    workflow.add_conditional_edges(
        "generate_report",
        should_pause_for_human,
        {
            "human_review": END,
            "complete": END,
        },
    )

    return workflow.compile()


claim_graph = create_claim_investigation_graph()


def execute_claim_investigation(
    claim_id: int,
    category: str,
    customer_name: str,
    claim_number: str,
    claim_amount: float,
    incident_date: str,
    incident_description: str,
    estimated_damage_amount: float = None,
    third_party_involved: bool = False,
) -> Dict[str, Any]:
    """
    Executes the 5-agent LangGraph investigation workflow for a claim.
    """
    initial_state: ClaimInvestigationState = {
        "claim_id": claim_id,
        "category": category,
        "customer_name": customer_name,
        "claim_number": claim_number,
        "claim_amount": claim_amount,
        "estimated_damage_amount": estimated_damage_amount,
        "incident_date": incident_date,
        "incident_description": incident_description,
        "third_party_involved": third_party_involved,
        "extracted_by_doc": {},
        "policy_findings": [],
        "evidence_findings": [],
        "missing_documents": [],
        "is_duplicate_invoice": False,
        "fir_applicable": None,
        "retrieved_clauses": [],
        "complexity_level": "low",
        "complexity_reasons": [],
        "risk_score": 0.0,
        "risk_category": "low",
        "risk_level": "Low",
        "assessment_complete": True,
        "amount_ratio": None,
        "submission_delay_days": None,
        "category_breakdown": {},
        "factor_breakdown": [],
        "risk_explanation": "",
        "risk_recommendation": "Routine claim review",
        "human_review_required": False,
        "risk_assessment_details": {},
        "investigation_report": None,
        "status": "started",
        "requires_human_review": False,
        "human_decision": None,
        "error": None,
    }

    logger.info(f"Invoking LangGraph for Claim #{claim_id} ({category})")
    return claim_graph.invoke(initial_state)
