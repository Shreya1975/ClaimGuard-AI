from datetime import datetime, timezone, date
from sqlalchemy import Column, Integer, String, Float, Date, DateTime, Text, ForeignKey, JSON, Boolean
from sqlalchemy.orm import relationship
from app.database.session import Base

class Claim(Base):
    __tablename__ = "claims"

    id = Column(Integer, primary_key=True, index=True)
    claim_number = Column(String(100), unique=True, index=True, nullable=False)
    policy_id = Column(Integer, ForeignKey("policies.id", ondelete="SET NULL"), nullable=True)
    category = Column(String(50), index=True, nullable=False) # motor, property
    customer_name = Column(String(255), nullable=False)
    policy_number = Column(String(100), index=True, nullable=False)
    claim_amount = Column(Float, nullable=False)
    incident_date = Column(Date, nullable=False)
    incident_description = Column(Text, nullable=False)
    status = Column(String(50), default="submitted", index=True, nullable=False)
    # status: submitted, extracting, investigating, review_required, escalated, approved_routine, closed
    
    # FNOL (First Notice of Loss) Extended Fields
    contact_email = Column(String(255), nullable=True)
    contact_phone = Column(String(50), nullable=True)
    incident_time = Column(String(20), nullable=True)
    incident_location = Column(String(255), nullable=True)
    estimated_damage_amount = Column(Float, nullable=True)
    third_party_involved = Column(Boolean, default=False)
    third_party_details = Column(JSON, default=dict)
    
    # Claim Complexity Classification
    complexity_level = Column(String(50), default="low") # low, medium, high
    complexity_reasons = Column(JSON, default=list)

    # ML Anomaly Detection Results
    ml_anomaly_score = Column(Float, nullable=True)
    ml_is_anomaly = Column(Boolean, default=False)
    ml_anomaly_explanation = Column(JSON, default=dict)

    # Domain specific details (vehicle registration, make/model, or property address, property type)
    details = Column(JSON, default=dict)
    
    created_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    created_by_user = relationship("User", back_populates="claims_created", foreign_keys=[created_by_id])
    policy = relationship("Policy", back_populates="claims", foreign_keys=[policy_id])
    documents = relationship("Document", back_populates="claim", cascade="all, delete-orphan")
    extracted_fields = relationship("ExtractedField", back_populates="claim", cascade="all, delete-orphan")
    agent_runs = relationship("AgentRun", back_populates="claim", cascade="all, delete-orphan")
    findings = relationship("AgentFinding", back_populates="claim", cascade="all, delete-orphan")
    risk_assessment = relationship("RiskAssessment", back_populates="claim", uselist=False, cascade="all, delete-orphan")
    investigation_report = relationship("InvestigationReport", back_populates="claim", uselist=False, cascade="all, delete-orphan")
    review_decisions = relationship("ReviewDecision", back_populates="claim", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="claim", cascade="all, delete-orphan")
