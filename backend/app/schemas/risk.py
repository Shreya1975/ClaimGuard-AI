from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel

class RiskFactor(BaseModel):
    rule: str
    points: float
    max_points: float
    reason: str
    severity: str
    evidence: Optional[List[Dict[str, Any]]] = None

class RiskAssessmentResponse(BaseModel):
    id: int
    claim_id: int
    risk_score: float
    risk_category: str
    factor_breakdown: List[RiskFactor] = []
    explanation: str
    created_at: datetime

    class Config:
        from_attributes = True
