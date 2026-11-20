from datetime import date
from app.models.claim import Claim
from app.agents.document_agent import DocumentExtractionAgent
from app.agents.policy_agent import PolicyValidationAgent
from app.agents.evidence_agent import EvidenceVerificationAgent
from app.agents.risk_agent import RiskAssessmentAgent
from app.agents.report_agent import InvestigationReportAgent

def test_five_agents_lifecycle(db_session, test_officer):
    # Create test claim
    claim = Claim(
        claim_number="CLM-TEST-001",
        category="motor",
        customer_name="Test Citizen",
        policy_number="POL-MOT-2026-9999",
        claim_amount=50000.0,
        incident_date=date(2026, 10, 15),
        incident_description="Front bumper damaged",
        created_by_id=test_officer.id,
        status="submitted"
    )
    db_session.add(claim)
    db_session.commit()

    # 1. Document Extraction Agent
    doc_agent = DocumentExtractionAgent(db_session)
    doc_res = doc_agent.run(claim.id, "motor")
    assert doc_res["status"] == "success"

    # 2. Policy Validation Agent
    pol_agent = PolicyValidationAgent(db_session)
    pol_res = pol_agent.run(claim.id, {})
    assert pol_res["status"] == "success"

    # 3. Evidence Verification Agent
    evi_agent = EvidenceVerificationAgent(db_session)
    evi_res = evi_agent.run(claim.id, {})
    assert evi_res["status"] == "success"
    assert "missing_documents" in evi_res

    # 4. Risk Assessment Agent
    risk_agent = RiskAssessmentAgent(db_session)
    risk_res = risk_agent.run(claim.id, [], evi_res["missing_documents"], False)
    assert risk_res["status"] == "success"
    assert "risk_score" in risk_res
    assert risk_res["risk_category"] in ["low", "medium", "high"]

    # 5. Investigation Report Agent
    rep_agent = InvestigationReportAgent(db_session)
    rep_res = rep_agent.run(
        claim_id=claim.id,
        policy_findings=[],
        evidence_findings=[],
        risk_score=risk_res["risk_score"],
        risk_category=risk_res["risk_category"],
        missing_documents=evi_res["missing_documents"],
        factor_breakdown=risk_res["factor_breakdown"]
    )
    assert rep_res["status"] == "success"
    assert "executive_summary" in rep_res["report"]
    assert "recommended_action" in rep_res["report"]
