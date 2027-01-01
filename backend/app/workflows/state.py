from typing import Dict, List, Any, Optional, TypedDict, Annotated
import operator


class ClaimInvestigationState(TypedDict):
    """
    Shared typed state for LangGraph 5-agent orchestration.
    """
    claim_id: int
    category: str  # motor or property
    customer_name: str
    claim_number: str
    claim_amount: float
    estimated_damage_amount: float
    incident_date: str
    incident_description: str
    third_party_involved: bool

    # Ingested and classified document data (Agent 1)
    extracted_by_doc: Dict[str, Dict[str, Any]]

    # Agent findings collected across nodes (Agents 2 & 3)
    policy_findings: Annotated[List[Dict[str, Any]], operator.add]
    evidence_findings: Annotated[List[Dict[str, Any]], operator.add]
    missing_documents: List[str]
    is_duplicate_invoice: bool
    fir_applicable: Optional[bool]

    # RAG clauses (Agent 2)
    retrieved_clauses: List[Dict[str, Any]]

    # Claim Complexity Classification
    complexity_level: str
    complexity_reasons: List[str]

    # Explainable Risk Assessment outputs (Agent 4)
    risk_score: float
    risk_category: str
    risk_level: str
    assessment_complete: bool
    amount_ratio: Optional[float]
    submission_delay_days: Optional[int]
    category_breakdown: Dict[str, int]
    factor_breakdown: List[Dict[str, Any]]
    risk_explanation: str
    risk_recommendation: str
    human_review_required: bool
    risk_assessment_details: Dict[str, Any]

    # Final Investigation Report (Agent 5)
    investigation_report: Optional[Dict[str, Any]]

    # Workflow control
    status: str
    requires_human_review: bool
    human_decision: Optional[str]
    error: Optional[str]
