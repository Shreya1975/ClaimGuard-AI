from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class RiskFactor(BaseModel):
    factor: Optional[str] = None
    rule: Optional[str] = None
    category: Optional[str] = None
    points: float
    max_points: float = 0.0
    severity: str
    explanation: Optional[str] = None
    reason: Optional[str] = None
    evidence: Optional[List[Dict[str, Any]]] = None


class RiskCategoryBreakdown(BaseModel):
    financial_inconsistencies: int = 0
    cross_document_contradictions: int = 0
    missing_mandatory_documents: int = 0
    submission_delay: int = 0
    identity_inconsistencies: int = 0


class RiskAssessmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    claim_id: int
    risk_score: float
    risk_category: str
    risk_level: str = "Low"
    assessment_complete: bool = True
    incomplete_reasons: List[str] = []
    amount_ratio: Optional[float] = None
    submission_delay_days: Optional[int] = None
    category_breakdown: RiskCategoryBreakdown = RiskCategoryBreakdown()
    category_max_points: Dict[str, int] = {}
    risk_factors: List[RiskFactor] = []
    factor_breakdown: List[RiskFactor] = []
    contradictions: List[Dict[str, Any]] = []
    missing_documents: List[str] = []
    coverage_issues: List[Dict[str, Any]] = []
    recommendation: str = "Routine claim review"
    human_review_required: bool = False
    explanation: str
    governance_disclaimer: str = (
        "This score is a deterministic, evidence-based investigation-priority indicator "
        "(0-100 scale) derived from verified documentary checks. It is NOT a fraud probability "
        "and does NOT automatically approve or reject claims."
    )
    created_at: datetime
