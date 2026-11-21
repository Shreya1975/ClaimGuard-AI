from typing import Optional, List, Dict, Any
from datetime import date, datetime
from pydantic import BaseModel, Field, ConfigDict

class ClaimBase(BaseModel):
    customer_name: str
    policy_number: str
    category: str = Field(description="motor or property")
    claim_amount: float
    incident_date: date
    incident_description: str
    
    # FNOL First Notice of Loss fields
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    incident_time: Optional[str] = None
    incident_location: Optional[str] = None
    estimated_damage_amount: Optional[float] = None
    third_party_involved: bool = False
    third_party_details: Dict[str, Any] = Field(default_factory=dict)
    
    # Complexity & ML Anomaly
    complexity_level: Optional[str] = "low"
    complexity_reasons: List[str] = Field(default_factory=list)
    ml_anomaly_score: Optional[float] = None
    ml_is_anomaly: Optional[bool] = False
    ml_anomaly_explanation: Dict[str, Any] = Field(default_factory=dict)
    
    details: Dict[str, Any] = Field(default_factory=dict)

class ClaimCreate(ClaimBase):
    pass

class FNOLCreate(BaseModel):
    """
    Dedicated schema for First Notice of Loss (FNOL) customer or agent intake.
    """
    customer_name: str
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    policy_number: str
    category: str = Field(description="motor or property")
    incident_date: date
    incident_time: Optional[str] = None
    incident_location: str
    incident_description: str
    estimated_damage_amount: float
    claim_amount: Optional[float] = None
    third_party_involved: bool = False
    third_party_details: Dict[str, Any] = Field(default_factory=dict)
    details: Dict[str, Any] = Field(default_factory=dict)

class FNOLResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    claim_id: int
    claim_number: str
    registration_status: str
    customer_name: str
    policy_number: str
    category: str
    incident_date: date
    estimated_damage_amount: float
    created_at: datetime
    required_documents: List[str]
    message: str

class ClaimUpdate(BaseModel):
    customer_name: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    incident_location: Optional[str] = None
    claim_amount: Optional[float] = None
    estimated_damage_amount: Optional[float] = None
    incident_date: Optional[date] = None
    incident_description: Optional[str] = None
    status: Optional[str] = None
    details: Optional[Dict[str, Any]] = None

class DocumentBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    document_type: str
    original_filename: str
    file_size: int
    mime_type: str
    uploaded_at: datetime

class ClaimResponse(ClaimBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    claim_number: str
    policy_id: Optional[int] = None
    status: str
    created_by_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    documents: List[DocumentBrief] = []

class ClaimListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    claim_number: str
    category: str
    customer_name: str
    policy_number: str
    claim_amount: float
    incident_date: date
    status: str
    created_at: datetime
    complexity_level: Optional[str] = "low"
    ml_is_anomaly: Optional[bool] = False
    risk_score: Optional[float] = None
    risk_category: Optional[str] = None

class ClaimComplexityResponse(BaseModel):
    claim_id: int
    claim_number: str
    complexity_level: str # low, medium, high
    complexity_score: int
    reasons: List[str]
    recommended_reviewer_tier: str
    metrics: Dict[str, Any]

class AnomalyDetectionResponse(BaseModel):
    claim_id: int
    claim_number: str
    rule_based_anomalies: List[Dict[str, Any]]
    ml_anomaly_detection: Dict[str, Any]
    combined_assessment: str
    limitations_disclaimer: str
