from datetime import datetime, timezone
from sqlalchemy import Column, Integer, Float, String, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from app.database.session import Base

class RiskAssessment(Base):
    __tablename__ = "risk_assessments"

    id = Column(Integer, primary_key=True, index=True)
    claim_id = Column(Integer, ForeignKey("claims.id", ondelete="CASCADE"), unique=True, nullable=False)
    risk_score = Column(Float, nullable=False) # Normalized 0-100
    risk_category = Column(String(50), nullable=False) # low (0-29), medium (30-59), high (60-100)
    factor_breakdown = Column(JSON, default=list) 
    # [
    #   {"rule": "Policy Validity", "points": 25, "max_points": 25, "reason": "...", "severity": "high"},
    #   ...
    # ]
    explanation = Column(Text, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    claim = relationship("Claim", back_populates="risk_assessment")
