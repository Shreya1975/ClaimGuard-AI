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

def test_customer_portal_rbac_and_data_isolation(db_session, test_customer, test_officer):
    import pytest
    from fastapi import HTTPException
    from app.schemas.claim import FNOLCreate
    from app.schemas.user import UserUpdate
    from app.api.routes import investigation

    # 1. Customer submits FNOL
    fnol_in = FNOLCreate(
        customer_name="Rajesh Kumar",
        contact_email="test_customer@claimguard.ai",
        contact_phone="+91 98201 44552",
        policy_number="POL-MOT-2026-9011",
        category="motor",
        incident_date=date(2026, 10, 12),
        incident_location="Western Express Highway",
        incident_description="Moderate vehicle scrape while turning left",
        estimated_damage_amount=45000.0,
        claim_amount=43500.0
    )
    fnol_resp = claims.submit_fnol(fnol_in=fnol_in, db=db_session, current_user=test_customer)
    assert fnol_resp["registration_status"] == "registered_pending_documents"
    claim_id = fnol_resp["claim_id"]

    # 2. Customer can view their own claim
    cust_claim = claims.get_claim(claim_id=claim_id, db=db_session, current_user=test_customer)
    assert cust_claim.id == claim_id

    # 3. Customer listing only returns their claims and masks internal risk scores
    cust_list = claims.list_claims(category=None, status=None, search=None, db=db_session, current_user=test_customer)
    assert all(c["customer_name"] == "Rajesh Kumar" for c in cust_list)
    assert all(c["risk_score"] is None for c in cust_list)
    assert all(c["ml_is_anomaly"] is False for c in cust_list)

    # 4. Customer blocked from internal investigation endpoints
    with pytest.raises(HTTPException) as exc_info:
        claims.get_claim_complexity(claim_id=claim_id, db=db_session, current_user=test_customer)
    assert exc_info.value.status_code == 403

    with pytest.raises(HTTPException) as exc_info:
        claims.get_claim_anomaly_analysis(claim_id=claim_id, db=db_session, current_user=test_customer)
    assert exc_info.value.status_code == 403

    with pytest.raises(HTTPException) as exc_info:
        claims.get_claim_evidence_lineage(claim_id=claim_id, db=db_session, current_user=test_customer)
    assert exc_info.value.status_code == 403

    with pytest.raises(HTTPException) as exc_info:
        investigation.trigger_investigation(claim_id=claim_id, db=db_session, current_user=test_customer)
    assert exc_info.value.status_code == 403

    with pytest.raises(HTTPException) as exc_info:
        review.record_review_decision(
            claim_id=claim_id,
            decision_in=ReviewDecisionCreate(decision_type="approve_routine", notes="Unauthorized"),
            db=db_session,
            current_user=test_customer
        )
    assert exc_info.value.status_code == 403

    # 5. Customer Dashboard Statistics
    cust_stats = dashboard.get_customer_dashboard_stats(db=db_session, current_user=test_customer)
    assert cust_stats["total_claims"] >= 1
    assert cust_stats["customer_email"] == "test_customer@claimguard.ai"

    # 6. Customer Profile Update
    updated_profile = auth.update_profile(
        profile_in=UserUpdate(full_name="Rajesh M. Kumar"),
        db=db_session,
        current_user=test_customer
    )
    assert updated_profile.full_name == "Rajesh M. Kumar"
