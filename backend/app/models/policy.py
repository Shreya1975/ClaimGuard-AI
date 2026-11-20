from datetime import datetime, timezone, date
from sqlalchemy import Column, Integer, String, Float, Date, DateTime, Boolean, JSON, ForeignKey
from sqlalchemy.orm import relationship
from app.database.session import Base

class Policy(Base):
    __tablename__ = "policies"

    id = Column(Integer, primary_key=True, index=True)
    policy_number = Column(String(100), unique=True, index=True, nullable=False)
    category = Column(String(50), nullable=False) # motor, property
    customer_name = Column(String(255), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    coverage_limit = Column(Float, nullable=False)
    deductible = Column(Float, default=0.0)
    exclusions = Column(JSON, default=list) # List of exclusion clauses/terms
    terms = Column(JSON, default=dict) # Other terms and covered perils
    document_id = Column(Integer, nullable=True) # Linked policy PDF if uploaded
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    claims = relationship("Claim", back_populates="policy")
