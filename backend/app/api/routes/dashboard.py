from typing import List, Dict, Any
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, desc

from app.database.session import get_db
from app.models.claim import Claim
from app.models.risk_assessment import RiskAssessment
from app.models.audit_log import AuditLog
from app.models.user import User
from app.api.deps import get_current_user

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

@router.get("/statistics")
def get_dashboard_statistics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Computes real-time statistics and chart distributions strictly from actual database entities.
    """
    total_claims = db.query(Claim).count()
    motor_claims = db.query(Claim).filter(Claim.category == "motor").count()
    property_claims = db.query(Claim).filter(Claim.category == "property").count()
    
    pending_investigations = db.query(Claim).filter(Claim.status.in_(["submitted", "extracting", "investigating"])).count()
    claims_requiring_review = db.query(Claim).filter(Claim.status == "review_required").count()
    approved_claims = db.query(Claim).filter(Claim.status == "approved_routine").count()
    escalated_claims = db.query(Claim).filter(Claim.status == "escalated").count()

    # Risk distributions
    low_risk = db.query(RiskAssessment).filter(RiskAssessment.risk_category == "low").count()
    medium_risk = db.query(RiskAssessment).filter(RiskAssessment.risk_category == "medium").count()
    high_risk = db.query(RiskAssessment).filter(RiskAssessment.risk_category == "high").count()

    # Claims by status distribution
    status_counts = db.query(Claim.status, func.count(Claim.id)).group_by(Claim.status).all()
    claims_by_status = [{"status": s, "count": c} for s, c in status_counts]

    # Risk distribution chart data
    risk_distribution = [
        {"name": "Low Risk (0-29)", "value": low_risk, "color": "#10B981"},
        {"name": "Medium Risk (30-59)", "value": medium_risk, "color": "#F59E0B"},
        {"name": "High Risk (60-100)", "value": high_risk, "color": "#EF4444"}
    ]

    # Category distribution chart
    category_distribution = [
        {"name": "Motor Insurance", "count": motor_claims, "color": "#3B82F6"},
        {"name": "Property Insurance", "count": property_claims, "color": "#8B5CF6"}
    ]

    return {
        "total_claims": total_claims,
        "motor_claims": motor_claims,
        "property_claims": property_claims,
        "pending_investigations": pending_investigations,
        "claims_requiring_review": claims_requiring_review,
        "approved_claims": approved_claims,
        "escalated_claims": escalated_claims,
        "low_risk": low_risk,
        "medium_risk": medium_risk,
        "high_risk": high_risk,
        "claims_by_status": claims_by_status,
        "risk_distribution": risk_distribution,
        "category_distribution": category_distribution
    }

@router.get("/recent-claims")
def get_recent_claims(
    limit: int = 5,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    claims = db.query(Claim).order_by(desc(Claim.created_at)).limit(limit).all()
    results = []
    for c in claims:
        ra = db.query(RiskAssessment).filter(RiskAssessment.claim_id == c.id).first()
        results.append({
            "id": c.id,
            "claim_number": c.claim_number,
            "customer_name": c.customer_name,
            "category": c.category,
            "claim_amount": c.claim_amount,
            "status": c.status,
            "created_at": c.created_at,
            "risk_score": ra.risk_score if ra else None,
            "risk_category": ra.risk_category if ra else None
        })
    return results
