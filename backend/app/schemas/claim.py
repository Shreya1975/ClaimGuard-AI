from typing import Optional, List, Dict, Any
from datetime import date, datetime
from pydantic import BaseModel, Field

class ClaimBase(BaseModel):
    customer_name: str
    policy_number: str
    category: str = Field(description="motor or property")
    claim_amount: float
    incident_date: date
    incident_description: str
    details: Dict[str, Any] = Field(default_factory=dict)

class ClaimCreate(ClaimBase):
    pass

class ClaimUpdate(BaseModel):
    customer_name: Optional[str] = None
    claim_amount: Optional[float] = None
    incident_date: Optional[date] = None
    incident_description: Optional[str] = None
    status: Optional[str] = None
    details: Optional[Dict[str, Any]] = None

class DocumentBrief(BaseModel):
    id: int
    document_type: str
    original_filename: str
    file_size: int
    mime_type: str
    uploaded_at: datetime

    class Config:
        from_attributes = True

class ClaimResponse(ClaimBase):
    id: int
    claim_number: str
    policy_id: Optional[int] = None
    status: str
    created_by_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    documents: List[DocumentBrief] = []

    class Config:
        from_attributes = True

class ClaimListResponse(BaseModel):
    id: int
    claim_number: str
    category: str
    customer_name: str
    policy_number: str
    claim_amount: float
    incident_date: date
    status: str
    created_at: datetime
    risk_score: Optional[float] = None
    risk_category: Optional[str] = None

    class Config:
        from_attributes = True
