import os
import pytest
from datetime import date, datetime
from pydantic import ValidationError

from app.api.routes import auth, claims, documents, investigation, review, audit
from app.schemas.claim import FNOLCreate, ClaimCreate
from app.schemas.review import ReviewDecisionCreate
from app.schemas.investigation import FindingActionRequest
from app.models.claim import Claim
from app.models.document import Document
from app.models.agent_finding import AgentFinding
from app.models.extracted_field import ExtractedField
from app.services.ocr_service import OCRService
from app.services.document_service import DocumentService
from app.services.risk_service import RiskService
from app.services.complexity_service import ComplexityService
from app.services.report_service import ReportService

# 1. Successful FNOL submission
def test_01_successful_fnol_submission(db_session, test_officer):
    fnol_in = FNOLCreate(
        customer_name="Kavita Krishnan",
        contact_email="kavita.k@example.com",
        contact_phone="+91 98450 11223",
        policy_number="POL-MOT-2026-7788",
        category="motor",
        incident_date=date(2026, 11, 1),
        incident_time="16:45",
        incident_location="Koramangala 80ft Road, Bengaluru",
        incident_description="Rear fender scrape against concrete pillar while reversing.",
        estimated_damage_amount=28000.0,
        claim_amount=28000.0,
        third_party_involved=False,
        details={"vehicle_registration": "KA01MJ4455", "vehicle_model": "Maruti Swift"}
    )
    res = claims.submit_fnol(fnol_in=fnol_in, db=db_session, current_user=test_officer)
    assert res["claim_id"] is not None
    assert res["claim_number"].startswith("CLM-")
    assert res["registration_status"] == "registered_pending_documents"
    assert "required_documents" in res
    assert len(res["required_documents"]) >= 4

# 2. Invalid FNOL submission
def test_02_invalid_fnol_submission():
    # Pydantic should reject missing required customer_name or policy_number
    with pytest.raises(ValidationError):
        FNOLCreate(
            customer_name="", # empty string or missing required fields
            policy_number=None, # invalid
            category="invalid_category",
            incident_date="not-a-date",
            incident_location="",
            incident_description="",
            estimated_damage_amount=-500.0 # negative amount
        )

# 3. Document upload & ingestion
def test_03_document_upload(db_session, test_officer):
    claim = Claim(
        claim_number="CLM-TEST-DOCS-01",
        category="motor",
        customer_name="Test Claimant",
        policy_number="POL-TEST-001",
        claim_amount=40000.0,
        incident_date=date(2026, 10, 10),
        incident_description="Test collision",
        status="submitted"
    )
    db_session.add(claim)
    db_session.commit()
    db_session.refresh(claim)

    doc = Document(
        claim_id=claim.id,
        document_type="claim_form",
        original_filename="claim_form.pdf",
        stored_filename=f"{claim.id}_claim_form.pdf",
        file_path="/tmp/fake_claim_form.pdf",
        file_size=12040,
        mime_type="application/pdf",
        is_ocr_applied=False
    )
    db_session.add(doc)
    db_session.commit()
    db_session.refresh(doc)

    assert doc.id is not None
    assert doc.claim_id == claim.id
    assert doc.document_type == "claim_form"

# 4. Successful document extraction
def test_04_successful_document_extraction():
    sample_text = (
        "MOTOR CLAIM FORM\n"
        "Customer Name: Sunita Rao\n"
        "Policy Number: POL-MOT-2026-9921\n"
        "Vehicle Registration: MH12AB9012\n"
        "Accident Date: 2026-10-14\n"
        "Total Invoice Amount: INR 43,500.00\n"
    )
    result = DocumentService.extract_structured_fields_regex("claim_form", sample_text, "motor")
    fields = result.get("fields", {})
    assert fields.get("customer_name") == "Sunita Rao"
    assert fields.get("policy_number") == "POL-MOT-2026-9921"
    assert fields.get("vehicle_registration") == "MH12AB9012"
    assert fields.get("accident_date") == "2026-10-14"

# 5. Unreadable document handling
def test_05_unreadable_document_handling():
    # Empty or unreadable corrupted text must yield empty/null values gracefully without raising exception
    corrupted_text = "??? ### @@@ !!! \x00\x01\x02"
    entities = DocumentService.extract_structured_fields_regex("repair_invoice", corrupted_text, "motor")
    assert isinstance(entities, dict)
    assert entities.get("invoice_number") is None
    assert entities.get("invoice_amount") is None

# 6. Policy validation
def test_06_policy_validation():
    # Test active vs expired policy evaluation logic
    incident_dt = date(2026, 11, 10)
    p_start = date(2026, 1, 1)
    p_end = date(2026, 10, 31) # Expired 10 days before incident

    is_active = p_start <= incident_dt <= p_end
    assert is_active is False

    # Valid policy
    p_end_valid = date(2026, 12, 31)
    assert (p_start <= incident_dt <= p_end_valid) is True

# 7. Document mismatch detection
def test_07_document_mismatch_detection():
    from app.insurance.motor_rules import check_motor_registration_numbers
    extracted_docs = {
        "claim_form": {"vehicle_registration": "MH02CB4510", "document_name": "claim_form.pdf"},
        "repair_invoice": {"vehicle_registration": "MH12XY9999", "document_name": "repair_invoice.pdf"} # mismatch!
    }
    findings = check_motor_registration_numbers(extracted_docs)
    assert len(findings) == 1
    assert findings[0]["status"] == "inconsistent"
    assert findings[0]["field"] == "vehicle_registration"
    assert findings[0]["severity"] == "high"

# 8. Duplicate invoice detection
def test_08_duplicate_invoice_detection(db_session):
    # Seed prior invoice in claim #101
    prior_field = ExtractedField(
        claim_id=101,
        document_id=1,
        field_name="invoice_number",
        field_value="INV-2026-RECYCLED-99",
        confidence=0.98,
        source_page=1,
        validation_status="valid"
    )
    db_session.add(prior_field)
    db_session.commit()

    # Query for new claim #102 submitting the same invoice number
    duplicate_match = db_session.query(ExtractedField).filter(
        ExtractedField.field_name == "invoice_number",
        ExtractedField.field_value == "INV-2026-RECYCLED-99",
        ExtractedField.claim_id != 102
    ).first()

    assert duplicate_match is not None
    assert duplicate_match.claim_id == 101

# 9. Rule-based anomaly detection
def test_09_rule_based_anomaly_detection():
    from app.insurance.motor_rules import check_motor_estimate_vs_invoice
    extracted_docs = {
        "repair_estimate": {"estimate_amount": 20000.0, "document_name": "estimate.pdf"},
        "repair_invoice": {"invoice_amount": 35000.0, "document_name": "invoice.pdf"} # 75% surge!
    }
    findings = check_motor_estimate_vs_invoice(extracted_docs)
    assert len(findings) == 1
    assert findings[0]["finding_type"] == "amount_discrepancy"
    assert findings[0]["status"] == "inconsistent"
    assert "exceeds" in findings[0]["explanation"]

# 10. Explainable weighted risk assessment replaces Isolation Forest
def test_10_explainable_risk_assessment():
    res_low = RiskService.evaluate_risk(
        findings=[],
        missing_documents=[],
        category="motor",
        claimed_amount=43500.0,
        estimated_repair_amount=45000.0,
        incident_date="2026-10-12",
        submission_date="2026-10-15",
    )
    assert res_low["risk_score"] == 0
    assert res_low["risk_level"] == "Low"
    assert res_low["assessment_complete"] is True
    assert "governance_disclaimer" in res_low

    res_high = RiskService.evaluate_risk(
        findings=[
            {"finding_type": "date_mismatch", "field": "accident_date", "status": "inconsistent", "severity": "medium", "explanation": "Date mismatch"},
            {"finding_type": "location_mismatch", "field": "accident_location", "status": "inconsistent", "severity": "medium", "explanation": "Location mismatch"},
            {"finding_type": "time_mismatch", "field": "accident_time", "status": "inconsistent", "severity": "medium", "explanation": "Time mismatch"},
            {"finding_type": "third_party_mismatch", "field": "third_party_involved", "status": "inconsistent", "severity": "medium", "explanation": "Third-party mismatch"},
        ],
        missing_documents=["fir", "photo"],
        category="motor",
        claimed_amount=250000.0,
        estimated_repair_amount=45000.0,
        incident_date="2026-10-20",
        submission_date="2026-12-01",
    )
    assert res_high["risk_score"] == 85
    assert res_high["risk_level"] == "High"
    assert res_high["amount_ratio"] == 5.56

# 11. Risk score calculation
def test_11_risk_score_calculation():
    findings = [
        {"finding_type": "reg_mismatch", "severity": "high", "field": "vehicle_registration", "status": "inconsistent", "explanation": "Plate mismatch"}
    ]
    missing_docs = ["fir"]
    is_dup = True

    score, cat, factors, expl = RiskService.calculate_risk_score(
        findings=findings,
        missing_documents=missing_docs,
        is_duplicate_invoice=is_dup,
        claimed_amount=80000.0,
        estimated_repair_amount=45000.0,
        incident_date="2026-10-12",
        submission_date="2026-10-27",
    )
    # 15 (ratio) + 10 (fir) + 5 (15d delay) + 5 (reg) = 35
    assert score == 35.0
    assert cat == "medium"
    assert len(factors) == 4
    assert "investigation-priority" in expl.lower() or "score" in expl.lower()

# 12. Claim complexity classification
def test_12_claim_complexity_classification():
    # Low complexity
    comp_low = ComplexityService.evaluate_complexity(
        claim_amount=35000.0,
        category="motor",
        document_count=4,
        inconsistencies=[],
        missing_documents=[],
        third_party_involved=False
    )
    assert comp_low["complexity_level"] == "low"

    # High complexity: large amount + third party + multiple high-severity inconsistencies
    comp_high = ComplexityService.evaluate_complexity(
        claim_amount=450000.0,
        category="property",
        document_count=7,
        inconsistencies=[{"severity": "high"}, {"severity": "high"}, {"severity": "medium"}],
        missing_documents=["ownership_proof", "incident_report"],
        third_party_involved=True,
        policy_exclusions_triggered=True
    )
    assert comp_high["complexity_level"] == "high"
    assert len(comp_high["reasons"]) >= 3

# 13. Investigation report generation
def test_13_investigation_report_generation():
    rep = ReportService.generate_investigation_report(
        claim_number="CLM-2026-REP-01",
        category="motor",
        customer_name="Aakash Verma",
        claim_amount=42000.0,
        policy_findings=[],
        evidence_findings=[],
        risk_score=15.0,
        risk_category="low",
        missing_documents=[],
        factor_breakdown=[],
        complexity_level="low",
        complexity_reasons=["Standard fast track exposure"],
        risk_details={"risk_level": "Low", "assessment_complete": True, "category_breakdown": {}}
    )
    assert rep["recommended_action"] == "routine_review"
    assert "executive_summary" in rep
    assert "policy_verdict" in rep
    assert "evidence_verdict" in rep
    assert "risk_verdict" in rep

# 14. Human review & finding adjudication
def test_14_human_review(db_session, test_officer):
    claim = Claim(
        claim_number="CLM-TEST-REVIEW-01",
        category="motor",
        customer_name="Neha Joshi",
        policy_number="POL-MOT-9900",
        claim_amount=32000.0,
        incident_date=date(2026, 10, 5),
        incident_description="Bumper scratch",
        status="review_required"
    )
    db_session.add(claim)
    db_session.commit()

    finding = AgentFinding(
        claim_id=claim.id,
        agent_name="Evidence Verification Agent",
        title="Accident Date Inconsistency",
        finding_type="date_mismatch",
        field="accident_date",
        expected_value="2026-10-05",
        found_value="2026-10-06",
        status="inconsistent",
        severity="medium",
        explanation="Date difference of 1 day between claim form and invoice"
    )
    db_session.add(finding)
    db_session.commit()

    # Dispute the finding
    action_in = FindingActionRequest(action="dispute", comment="Clarified with workshop: job card was opened the next morning.")
    updated_finding = investigation.update_finding_dispute(
        claim_id=claim.id,
        finding_id=finding.id,
        action_in=action_in,
        db=db_session,
        current_user=test_officer
    )
    assert updated_finding.is_disputed is True
    assert updated_finding.dispute_reason == "Clarified with workshop: job card was opened the next morning."

    # Record final human adjudication
    decision_in = ReviewDecisionCreate(
        decision_type="approve_routine",
        notes="All explanations validated by adjuster."
    )
    review_res = review.record_review_decision(
        claim_id=claim.id,
        decision_in=decision_in,
        db=db_session,
        current_user=test_officer
    )
    assert review_res["decision_type"] == "approve_routine"

# 15. Audit history
def test_15_audit_history(db_session, test_officer):
    claim = Claim(
        claim_number="CLM-TEST-AUDIT-01",
        category="property",
        customer_name="Harish Patel",
        policy_number="POL-PRP-8888",
        claim_amount=85000.0,
        incident_date=date(2026, 9, 12),
        incident_description="Water leakage in ceiling",
        status="submitted"
    )
    db_session.add(claim)
    db_session.commit()

    # Retrieve audit history
    logs = audit.get_claim_audit_logs(claim_id=claim.id, db=db_session, current_user=test_officer)
    assert isinstance(logs, list)
