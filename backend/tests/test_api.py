from datetime import date
from app.api.routes import auth, claims, dashboard, review, audit
from app.schemas.claim import ClaimCreate
from app.schemas.review import ReviewDecisionCreate

def test_api_route_handlers_flow(db_session, test_officer):
    # 1. Auth Me
    current_u = auth.read_current_user(current_user=test_officer)
    assert current_u.email == "test_officer@claimguard.ai"

    # 2. Create Claim
    claim_in = ClaimCreate(
        customer_name="Priya Nair",
        policy_number="POL-MOT-2026-8888",
        category="motor",
        claim_amount=35000.0,
        incident_date=date(2026, 10, 12),
        incident_description="Left door scraped against pillar in basement",
        details={"vehicle_registration": "MH01AB1234"}
    )
    claim = claims.create_claim(claim_in=claim_in, db=db_session, current_user=test_officer)
    assert claim.claim_number.startswith("CLM-")
    assert claim.id is not None

    # 3. List Claims
    claims_list = claims.list_claims(category="motor", status=None, search=None, db=db_session, current_user=test_officer)
    assert len(claims_list) >= 1
    assert claims_list[0]["customer_name"] == "Priya Nair"

    # 4. Get Single Claim
    single_claim = claims.get_claim(claim_id=claim.id, db=db_session, current_user=test_officer)
    assert single_claim.id == claim.id

    # 5. Dashboard Statistics
    dash_stats = dashboard.get_dashboard_statistics(db=db_session, current_user=test_officer)
    assert dash_stats["total_claims"] >= 1
    assert dash_stats["motor_claims"] >= 1

    # 6. Record Review Decision
    decision_in = ReviewDecisionCreate(
        decision_type="approve_routine",
        notes="Verified receipts and documents match policy schedule. Approved."
    )
    decision = review.record_review_decision(
        claim_id=claim.id,
        decision_in=decision_in,
        db=db_session,
        current_user=test_officer
    )
    assert decision["decision_type"] == "approve_routine"

    # 7. Audit Logs
    audit_logs = audit.get_claim_audit_logs(claim_id=claim.id, db=db_session, current_user=test_officer)
    assert len(audit_logs) >= 2 # Claim created + Decision recorded
    actions = [l["action"] for l in audit_logs]
    assert "CLAIM_CREATED" in actions
    assert "REVIEW_DECISION_RECORDED" in actions
