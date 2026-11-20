from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel

class AgentEvidenceRef(BaseModel):
    document: str
    page: int
    excerpt: Optional[str] = None

class AgentFindingResponse(BaseModel):
    id: int
    claim_id: int
    agent_name: str
    finding_type: str
    field: str
    expected_value: Optional[str]
    found_value: Optional[str]
    status: str
    severity: str
    explanation: str
    evidence_docs: List[Dict[str, Any]] = []
    is_disputed: bool
    is_resolved: bool
    created_at: datetime

    class Config:
        from_attributes = True

class AgentRunResponse(BaseModel):
    id: int
    claim_id: int
    agent_name: str
    status: str
    start_time: datetime
    end_time: Optional[datetime]
    execution_time_ms: int
    logs: List[Dict[str, Any]] = []

    class Config:
        from_attributes = True

class InvestigationReportResponse(BaseModel):
    id: int
    claim_id: int
    executive_summary: str
    policy_verdict: str
    evidence_verdict: str
    risk_verdict: str
    recommended_action: str
    missing_documents: List[str] = []
    key_findings_summary: List[Dict[str, Any]] = []
    generated_at: datetime

    class Config:
        from_attributes = True

class InvestigationStatusResponse(BaseModel):
    claim_id: int
    status: str
    agent_runs: List[AgentRunResponse]
    findings: List[AgentFindingResponse]
    risk_score: Optional[float] = None
    risk_category: Optional[str] = None
    report: Optional[InvestigationReportResponse] = None
