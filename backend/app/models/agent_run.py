from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.database.session import Base

class AgentRun(Base):
    __tablename__ = "agent_runs"

    id = Column(Integer, primary_key=True, index=True)
    claim_id = Column(Integer, ForeignKey("claims.id", ondelete="CASCADE"), nullable=False)
    agent_name = Column(String(100), nullable=False)
    # document_extractor, policy_validator, evidence_verifier, risk_assessor, report_generator
    status = Column(String(50), default="running") # running, completed, failed, paused
    start_time = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    end_time = Column(DateTime, nullable=True)
    execution_time_ms = Column(Integer, default=0)
    logs = Column(JSON, default=list) # List of log messages/milestones
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    claim = relationship("Claim", back_populates="agent_runs")
