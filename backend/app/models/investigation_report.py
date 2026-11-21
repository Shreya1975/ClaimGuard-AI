from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from app.database.session import Base

class InvestigationReport(Base):
    __tablename__ = "investigation_reports"

    id = Column(Integer, primary_key=True, index=True)
    claim_id = Column(Integer, ForeignKey("claims.id", ondelete="CASCADE"), unique=True, nullable=False)
    executive_summary = Column(Text, nullable=False)
    policy_verdict = Column(Text, nullable=False)
    evidence_verdict = Column(Text, nullable=False)
    risk_verdict = Column(Text, nullable=False)
    recommended_action = Column(String(100), nullable=False)
    # routine_review, request_information, verify_conflict, manual_investigation, escalate
    complexity_level = Column(String(50), default="low") # low, medium, high
    complexity_reasons = Column(JSON, default=list)
    anomaly_results = Column(JSON, default=dict) # Rule-based + ML results
    missing_documents = Column(JSON, default=list) # List of missing required document types
    key_findings_summary = Column(JSON, default=list)
    generated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    claim = relationship("Claim", back_populates="investigation_report")
