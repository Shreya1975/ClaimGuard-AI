from app.workflows.graph import execute_claim_investigation
from app.models.claim import Claim
from datetime import date

def test_langgraph_full_execution(db_session, test_officer):
    claim = Claim(
        claim_number="CLM-WF-001",
        category="motor",
        customer_name="Aarav Sharma",
        policy_number="POL-MOT-2026-1111",
        claim_amount=25000.0,
        incident_date=date(2026, 9, 10),
        incident_description="Minor fender scratch",
        created_by_id=test_officer.id,
        status="submitted"
    )
    db_session.add(claim)
    db_session.commit()

    final_state = execute_claim_investigation(
        claim_id=claim.id,
        category="motor",
        customer_name=claim.customer_name,
        claim_number=claim.claim_number,
        claim_amount=claim.claim_amount,
        incident_date="2026-09-10",
        incident_description=claim.incident_description
    )

    assert final_state["claim_id"] == claim.id
    assert "investigation_report" in final_state
    assert final_state["investigation_report"] is not None
    assert "status" in final_state
