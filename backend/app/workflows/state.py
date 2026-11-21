from typing import Dict, List, Any, Optional, TypedDict, Annotated
import operator

class ClaimInvestigationState(TypedDict):
    """
    Shared typed state for LangGraph multi-agent orchestration.
    """
    claim_id: int
    category: str # motor or property
    customer_name: str
    claim_number: str
    claim_amount: float
    estimated_damage_amount: float
    incident_date: str
    incident_description: str
    third_party_involved: bool
    
    # Ingested and classified document data
    extracted_by_doc: Dict[str, Dict[str, Any]]
    
    # Agent findings collected across nodes
    policy_findings: Annotated[List[Dict[str, Any]], operator.add]
    evidence_findings: Annotated[List[Dict[str, Any]], operator.add]
    missing_documents: List[str]
    is_duplicate_invoice: bool
    
    # RAG clauses
    retrieved_clauses: List[Dict[str, Any]]
    
    # Anomaly Detection & Complexity
    ml_anomaly_result: Dict[str, Any]
    complexity_level: str
    complexity_reasons: List[str]
    
    # Risk assessment outputs
    risk_score: float
    risk_category: str
    factor_breakdown: List[Dict[str, Any]]
    risk_explanation: str
    
    # Final Investigation Report
    investigation_report: Optional[Dict[str, Any]]
    
    # Workflow control
    status: str
    requires_human_review: bool
    human_decision: Optional[str]
    error: Optional[str]
