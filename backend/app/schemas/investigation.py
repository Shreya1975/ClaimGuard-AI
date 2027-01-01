from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, ConfigDict

class AgentEvidenceRef(BaseModel):
    document: str
    page: int
    field: Optional[str] = None
    excerpt: Optional[str] = None

class AgentFindingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    claim_id: int
    agent_name: str
    title: Optional[str] = None
    finding_type: str
    field: str
    expected_value: Optional[str] = None
    found_value: Optional[str] = None
    status: str
    severity: str
    explanation: str
    evidence_docs: List[Dict[str, Any]] = []
    is_disputed: bool = False
    dispute_reason: Optional[str] = None
    is_resolved: bool = False
    resolved_by_id: Optional[int] = None
    created_at: datetime

class FindingActionRequest(BaseModel):
    action: str # "accept", "dispute", "resolve"
    comment: Optional[str] = None

class AgentRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    claim_id: int
    agent_name: str
    status: str
    start_time: datetime
    end_time: Optional[datetime] = None
    execution_time_ms: int
    logs: List[Dict[str, Any]] = []

class InvestigationReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    claim_id: int
    executive_summary: str
    policy_verdict: str
    evidence_verdict: str
    risk_verdict: str
    recommended_action: str
    complexity_level: Optional[str] = "low"
    complexity_reasons: List[str] = []
    anomaly_results: Dict[str, Any] = {}
    missing_documents: List[str] = []
    key_findings_summary: List[Dict[str, Any]] = []
    generated_at: datetime

class InvestigationStatusResponse(BaseModel):
    claim_id: int
    status: str
    agent_runs: List[AgentRunResponse]
    findings: List[AgentFindingResponse]
    risk_score: Optional[float] = None
    risk_category: Optional[str] = None
    risk_level: Optional[str] = None
    assessment_complete: Optional[bool] = None
    human_review_required: Optional[bool] = None
    complexity_level: Optional[str] = "low"
    report: Optional[InvestigationReportResponse] = None

class EvidenceLineageNode(BaseModel):
    claim_id: int
    claim_number: str
    customer_name: str
    documents: List[Dict[str, Any]]
    extracted_evidence: List[Dict[str, Any]]
    verification_findings: List[Dict[str, Any]]
    risk_and_evidence: Dict[str, Any]
    human_decisions: List[Dict[str, Any]]
