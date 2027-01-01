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
        {"name": "Low Risk (0-30)", "value": low_risk, "color": "#10B981"},
        {"name": "Medium Risk (31-60)", "value": medium_risk, "color": "#F59E0B"},
        {"name": "High Risk (61-100)", "value": high_risk, "color": "#EF4444"}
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
    query = db.query(Claim)
    is_customer = current_user.role == "customer"
    
    if is_customer:
        query = query.filter(
            (Claim.created_by_id == current_user.id) | 
            (Claim.contact_email == current_user.email)
        )
    
    claims = query.order_by(desc(Claim.created_at)).limit(limit).all()
    results = []
    for c in claims:
        ra = db.query(RiskAssessment).filter(RiskAssessment.claim_id == c.id).first() if not is_customer else None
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

@router.get("/customer-stats")
def get_customer_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Computes policyholder metrics strictly for the authenticated customer.
    No internal fraud or risk scores are calculated or exposed here.
    """
    user_claims_query = db.query(Claim).filter(
        (Claim.created_by_id == current_user.id) | 
        (Claim.contact_email == current_user.email)
    )
    total_claims = user_claims_query.count()
    in_progress = user_claims_query.filter(
        Claim.status.in_(["submitted", "extracting", "investigating", "review_required"])
    ).count()
    approved = user_claims_query.filter(Claim.status == "approved_routine").count()
    action_required = user_claims_query.filter(
        Claim.status.in_(["info_requested", "documents_required"])
    ).count()
    
    recent_claims_objs = user_claims_query.order_by(desc(Claim.created_at)).limit(5).all()
    recent_list = [{
        "id": c.id,
        "claim_number": c.claim_number,
        "category": c.category,
        "claim_amount": c.claim_amount,
        "status": c.status,
        "incident_date": str(c.incident_date),
        "created_at": c.created_at
    } for c in recent_claims_objs]

    return {
        "customer_name": current_user.full_name,
        "customer_email": current_user.email,
        "total_claims": total_claims,
        "in_progress": in_progress,
        "approved": approved,
        "action_required": action_required,
        "recent_claims": recent_list
    }
