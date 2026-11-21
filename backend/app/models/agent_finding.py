from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from app.database.session import Base

class AgentFinding(Base):
    __tablename__ = "agent_findings"

    id = Column(Integer, primary_key=True, index=True)
    claim_id = Column(Integer, ForeignKey("claims.id", ondelete="CASCADE"), nullable=False)
    agent_name = Column(String(100), nullable=False)
    title = Column(String(200), nullable=True)
    finding_type = Column(String(100), nullable=False) # date_mismatch, reg_mismatch, expired_policy, duplicate_invoice, coverage_exclusion, missing_document, amount_discrepancy
    field = Column(String(100), nullable=False)
    expected_value = Column(Text, nullable=True)
    found_value = Column(Text, nullable=True)
    status = Column(String(50), nullable=False) # consistent, inconsistent, missing, flagged, verified
    severity = Column(String(50), default="low") # low, medium, high
    explanation = Column(Text, nullable=False)
    evidence_docs = Column(JSON, default=list) # List of {"document": "xyz.pdf", "page": 1, "field": "...", "excerpt": "..."}
    is_disputed = Column(Boolean, default=False)
    dispute_reason = Column(Text, nullable=True)
    is_resolved = Column(Boolean, default=False)
    resolved_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    claim = relationship("Claim", back_populates="findings")
    resolved_by_user = relationship("User", foreign_keys=[resolved_by_id])
