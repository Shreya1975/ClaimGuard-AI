from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field

class ReviewDecisionCreate(BaseModel):
    decision_type: str = Field(description="approve_routine, request_info, escalate, resolve_finding, close_claim")
    notes: str
    requested_items: List[str] = Field(default_factory=list)

class ReviewDecisionResponse(BaseModel):
    id: int
    claim_id: int
    officer_id: Optional[int]
    officer_name: Optional[str] = None
    decision_type: str
    notes: str
    requested_items: List[str] = []
    created_at: datetime

    class Config:
        from_attributes = True

class DisputeFindingRequest(BaseModel):
    finding_id: int
    notes: str
