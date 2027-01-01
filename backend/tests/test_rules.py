from app.insurance.motor_rules import (
    check_motor_registration_numbers,
    check_motor_dates,
    check_motor_estimate_vs_invoice
)
from app.insurance.property_rules import (
    check_property_addresses,
    check_property_dates,
    check_property_estimate_vs_invoice
)
from app.services.risk_service import risk_service

def test_motor_registration_mismatch():
    extracted = {
        "claim_form": {"vehicle_registration": "MH02CB4510", "document_name": "claim_form.pdf", "page": 1},
        "rc": {"vehicle_registration": "MH02CB4510", "document_name": "rc.pdf", "page": 1},
        "repair_invoice": {"vehicle_registration": "MH02XY9999", "document_name": "repair_invoice.pdf", "page": 1} # Mismatch!
    }
    findings = check_motor_registration_numbers(extracted)
    assert len(findings) == 1
    assert findings[0]["finding_type"] == "reg_mismatch"
    assert findings[0]["severity"] == "high"
    assert findings[0]["status"] == "inconsistent"

def test_motor_date_mismatch():
    extracted = {
        "claim_form": {"accident_date": "2026-10-15", "document_name": "claim_form.pdf", "page": 1},
        "repair_invoice": {"accident_date": "2026-10-10", "document_name": "repair_invoice.pdf", "page": 1}
    }
    findings = check_motor_dates(extracted)
    assert len(findings) == 1
    assert findings[0]["finding_type"] == "date_mismatch"
    assert findings[0]["status"] == "inconsistent"

def test_motor_repair_estimate_surge():
    extracted = {
        "repair_estimate": {"repair_estimate": 30000, "document_name": "estimate.pdf", "page": 1},
        "repair_invoice": {"invoice_amount": 75000, "document_name": "invoice.pdf", "page": 1}
    }
    findings = check_motor_estimate_vs_invoice(extracted)
    assert len(findings) == 1
    assert findings[0]["finding_type"] == "amount_discrepancy"

def test_property_address_mismatch():
    extracted = {
        "claim_form": {"property_address": "Flat 402 Sea Green Worli Mumbai", "document_name": "claim.pdf", "page": 1},
        "repair_invoice": {"property_address": "Plot 88 Industrial Area Hadapsar Pune", "document_name": "invoice.pdf", "page": 1}
    }
    findings = check_property_addresses(extracted)
    assert len(findings) == 1
    assert findings[0]["finding_type"] == "address_mismatch"
    assert findings[0]["severity"] == "high"

def test_risk_score_calculation_and_normalization():
    findings = [
        {"finding_type": "reg_mismatch", "severity": "high", "field": "vehicle_registration", "status": "inconsistent", "explanation": "Reg mismatch", "evidence_docs": []},
        {"finding_type": "date_mismatch", "severity": "medium", "field": "accident_date", "status": "inconsistent", "explanation": "Date mismatch", "evidence_docs": []}
    ]
    missing = ["fir"]
    score, category, factors, explanation = risk_service.calculate_risk_score(
        findings,
        missing,
        is_duplicate_invoice=True,
        claimed_amount=80000.0,
        estimated_repair_amount=45000.0,
        incident_date="2026-10-12",
        submission_date="2026-10-27",
    )
    # 15 (ratio 1.78) + 10 (date) + 10 (fir) + 5 (15d delay) + 5 (reg) = 45
    assert score == 45.0
    assert category == "medium"
    assert len(factors) == 5
    assert 0 <= score <= 100
