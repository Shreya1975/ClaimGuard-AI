from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from app.database.session import Base

class ReviewDecision(Base):
    __tablename__ = "review_decisions"

    id = Column(Integer, primary_key=True, index=True)
    claim_id = Column(Integer, ForeignKey("claims.id", ondelete="CASCADE"), nullable=False)
    officer_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    decision_type = Column(String(100), nullable=False)
    # approve_routine, request_info, escalate, resolve_finding, close_claim
    notes = Column(Text, nullable=False)
    requested_items = Column(JSON, default=list) # List of documents or clarifications requested
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    claim = relationship("Claim", back_populates="review_decisions")
    officer = relationship("User", back_populates="review_decisions")
