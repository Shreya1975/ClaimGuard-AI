import pytest
from app.insurance.motor_rules import check_motor_estimate_vs_invoice
from app.insurance.property_rules import check_property_estimate_vs_invoice
from app.services.document_service import DocumentService
from app.services.risk_service import risk_service, RISK_RULE_WEIGHTS


class TestRepairCostDiscrepancy:
    """
    Comprehensive test suite verifying repair cost extraction, comparison,
    edge cases (Cases A to F), threshold evaluation, and risk scoring.
    """

    def test_case_a_small_difference_within_threshold(self):
        """Case A: Small difference within normal bounds (estimate 100,000, invoice 110,000, 10% diff) -> No finding."""
        extracted = {
            "repair_estimate": {"repair_estimate": 100000.0, "document_name": "estimate.pdf", "page": 1},
            "repair_invoice": {"invoice_amount": 110000.0, "document_name": "invoice.pdf", "page": 1}
        }
        motor_findings = check_motor_estimate_vs_invoice(extracted)
        property_findings = check_property_estimate_vs_invoice(extracted)

        assert len(motor_findings) == 0
        assert len(property_findings) == 0

    def test_case_b_large_difference_500_percent_high_severity(self):
        """
        Case B: Large difference (estimate ₹1,00,000 vs invoice ₹6,00,000, diff ₹5,00,000, 500%).
        Must flag with HIGH severity, exact structured explanation, and 15.0 risk points.
        """
        extracted = {
            "repair_estimate": {"repair_estimate": 100000.0, "document_name": "prelim_estimate.pdf", "page": 1},
            "repair_invoice": {"invoice_amount": 600000.0, "document_name": "final_invoice.pdf", "page": 1}
        }
        motor_findings = check_motor_estimate_vs_invoice(extracted)

        assert len(motor_findings) == 1
        finding = motor_findings[0]
        assert finding["finding_type"] == "amount_discrepancy"
        assert finding["field"] == "repair_cost"
        assert finding["status"] == "inconsistent"
        assert finding["severity"] == "high"
        assert finding["title"] == "Repair Cost Discrepancy Detected"
        assert "500.0%" in finding["explanation"]
        assert "₹100,000.00" in finding["explanation"]
        assert "₹600,000.00" in finding["explanation"]
        assert "₹500,000.00" in finding["explanation"]
        assert "REPAIR COST DISCREPANCY DETECTED" in finding["explanation"]

        # Verify risk assessment score integration
        score, category, factors, explanation = risk_service.calculate_risk_score(
            findings=motor_findings,
            missing_documents=[]
        )
        assert score >= 15.0
        amount_factor = next((f for f in factors if "Amount Discrepancy" in f["rule"] or "amount_discrepancy" in f["rule"].lower()), None)
        assert amount_factor is not None
        assert amount_factor["points"] == 15.0
        assert amount_factor["severity"] == "high"

    def test_case_c_matching_amounts(self):
        """Case C: Exact matching estimate and invoice -> No finding."""
        extracted = {
            "repair_estimate": {"repair_estimate": 75000.0, "document_name": "estimate.pdf"},
            "repair_invoice": {"invoice_amount": 75000.0, "document_name": "invoice.pdf"}
        }
        findings = check_motor_estimate_vs_invoice(extracted)
        assert len(findings) == 0

    def test_case_d_missing_invoice_or_estimate(self):
        """Case D: Missing one of the documents -> Gracefully returns empty list without error."""
        # Only estimate
        findings_no_inv = check_motor_estimate_vs_invoice({
            "repair_estimate": {"repair_estimate": 100000.0}
        })
        assert len(findings_no_inv) == 0

        # Only invoice
        findings_no_est = check_motor_estimate_vs_invoice({
            "repair_invoice": {"invoice_amount": 100000.0}
        })
        assert len(findings_no_est) == 0

    def test_case_e_zero_baseline_estimate(self):
        """Case E: Zero estimate (division by zero safeguard) -> Flags high severity without crash."""
        extracted = {
            "repair_estimate": {"repair_estimate": 0.0, "document_name": "zero_est.pdf"},
            "repair_invoice": {"invoice_amount": 250000.0, "document_name": "inv.pdf"}
        }
        findings = check_motor_estimate_vs_invoice(extracted)
        assert len(findings) == 1
        assert findings[0]["severity"] == "high"
        assert findings[0]["finding_type"] == "amount_discrepancy"
        assert "Baseline estimate is zero" in findings[0]["explanation"]

    def test_case_f_currency_formatting_and_normalization(self):
        """Case F: Strings formatted with INR, Rs., ₹, and commas -> Correctly parsed and compared."""
        extracted = {
            "repair_estimate": {"repair_estimate": "₹ 1,00,000.00", "document_name": "est.pdf"},
            "repair_invoice": {"invoice_amount": "INR 6,00,000.00", "document_name": "inv.pdf"}
        }
        findings = check_motor_estimate_vs_invoice(extracted)
        assert len(findings) == 1
        assert findings[0]["severity"] == "high"
        assert "500.0%" in findings[0]["explanation"]

    def test_document_service_regex_extraction_for_repair_documents(self):
        """Tests that DocumentService regex extractor parses estimate and invoice text patterns."""
        est_text = """
        AUTHORIZED WORKSHOP PRELIMINARY ESTIMATE
        Customer Name: Rajesh Kumar
        Vehicle Reg: MH02AB1234
        Estimated Repair Cost: ₹1,00,000
        Parts: 80,000 | Labor: 20,000
        """
        extracted_est = DocumentService.extract_structured_fields_regex("repair_estimate", est_text, "motor")
        fields_est = extracted_est["fields"]
        assert fields_est.get("repair_estimate") == 100000.0 or fields_est.get("estimate_amount") == 100000.0

        inv_text = """
        FINAL TAX INVOICE - SPEED REPAIRS LTD
        Invoice No: INV-2026-9921
        Actual Repair Invoice: ₹6,00,000
        Grand Total: INR 6,00,000.00
        """
        extracted_inv = DocumentService.extract_structured_fields_regex("repair_invoice", inv_text, "motor")
        fields_inv = extracted_inv["fields"]
        assert fields_inv.get("invoice_amount") == 600000.0 or fields_inv.get("repair_amount") == 600000.0

    def test_property_rules_threshold(self):
        """Tests property insurance 30% and ₹10,000 threshold."""
        # 25% increase (within property threshold of 30%)
        ext_below = {
            "repair_estimate": {"estimate_amount": 100000.0},
            "repair_invoice": {"repair_amount": 125000.0}
        }
        assert len(check_property_estimate_vs_invoice(ext_below)) == 0

        # 45% increase (exceeds property threshold of 30% and ₹10,000)
        ext_above = {
            "repair_estimate": {"estimate_amount": 100000.0},
            "repair_invoice": {"repair_amount": 145000.0}
        }
        prop_findings = check_property_estimate_vs_invoice(ext_above)
        assert len(prop_findings) == 1
        assert prop_findings[0]["severity"] == "medium"
        assert "45.0%" in prop_findings[0]["explanation"]

    def test_isolation_forest_deduplication_in_risk_service(self):
        """Verifies that an Isolation Forest amount outlier does not double-count if amount_discrepancy rule already triggered."""
        findings = [{
            "finding_type": "amount_discrepancy",
            "field": "repair_cost",
            "severity": "high",
            "explanation": "500% discrepancy detected"
        }]
        ml_result = {
            "is_anomaly": True,
            "anomaly_score": 0.45,
            "contributing_features": [
                {"feature": "amount_ratio", "interpretation": "Billed to estimate amount ratio 6.0"}
            ]
        }
        score, category, factors, explanation = risk_service.calculate_risk_score(
            findings=findings,
            missing_documents=[],
            ml_anomaly_result=ml_result
        )
        # amount_discrepancy should give 15.0 pts
        # Corroborating ML factor should give 0.0 pts (deduplicated)
        assert score == 15.0
        ml_factor = next((f for f in factors if "Corroborating" in f["rule"]), None)
        assert ml_factor is not None
        assert ml_factor["points"] == 0.0
