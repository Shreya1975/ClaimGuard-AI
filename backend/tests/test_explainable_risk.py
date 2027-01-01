from datetime import date, datetime, timezone
import pytest

from app.insurance.document_config import normalize_document_type, is_fir_or_incident_report_applicable
from app.insurance.motor_rules import (
    parse_date_safely,
    parse_time_to_minutes,
    times_differ,
    locations_match,
    names_match,
    check_policyholder_identity,
    check_incident_times,
    check_incident_locations,
    check_third_party_involvement,
)
from app.insurance.property_rules import (
    check_property_dates,
    check_property_addresses,
    check_property_damage_description,
)
from app.services.document_service import DocumentService
from app.services.risk_service import risk_service
from app.services.report_service import report_service
from app.models.claim import Claim
from app.models.risk_assessment import RiskAssessment
from app.models.investigation_report import InvestigationReport
from app.api.routes import investigation


class TestRequiredRiskScenarios:
    def test_case_1_low_risk_exact_0(self):
        res = risk_service.evaluate_risk(
            findings=[],
            missing_documents=[],
            category="motor",
            claimed_amount=43500.0,
            estimated_repair_amount=45000.0,
            incident_date="2026-10-12",
            submission_date="2026-10-15",  # 3 days delay
        )
        assert res["risk_score"] == 0
        assert res["risk_level"] == "Low"
        assert res["risk_category"] == "low"
        assert res["assessment_complete"] is True
        assert res["amount_ratio"] == 0.97
        assert res["submission_delay_days"] == 3
        assert res["recommendation"] == "Routine claim review"
        assert res["human_review_required"] is False
        assert sum(res["category_breakdown"].values()) == res["risk_score"]
        assert sum(f["points"] for f in res["risk_factors"]) == res["risk_score"]

    def test_case_2_medium_risk_exact_40(self):
        findings = [
            {
                "finding_type": "date_mismatch",
                "field": "accident_date",
                "expected_value": "2026-10-20",
                "found_value": "2026-10-12",
                "status": "inconsistent",
                "severity": "medium",
                "explanation": "Submitted accident date differs from supporting document.",
            }
        ]
        res = risk_service.evaluate_risk(
            findings=findings,
            missing_documents=["fir"],
            category="motor",
            claimed_amount=80000.0,
            estimated_repair_amount=45000.0,
            incident_date="2026-10-12",
            submission_date="2026-10-27",  # 15 days delay
        )
        assert res["category_breakdown"]["financial_inconsistencies"] == 15
        assert res["category_breakdown"]["cross_document_contradictions"] == 10
        assert res["category_breakdown"]["missing_mandatory_documents"] == 10
        assert res["category_breakdown"]["submission_delay"] == 5
        assert res["category_breakdown"]["identity_inconsistencies"] == 0
        assert res["risk_score"] == 40
        assert res["risk_level"] == "Medium"
        assert res["recommendation"] == "Additional verification required"
        assert sum(f["points"] for f in res["risk_factors"]) == res["risk_score"]

    def test_case_3_high_risk_exact_85(self):
        findings = [
            {
                "finding_type": "date_mismatch",
                "field": "accident_date",
                "expected_value": "2026-10-20",
                "found_value": "2026-10-12",
                "status": "inconsistent",
                "severity": "medium",
                "explanation": "Submitted date 2026-10-20 differs from document date 2026-10-12.",
            },
            {
                "finding_type": "location_mismatch",
                "field": "accident_location",
                "expected_value": "Pune-Mumbai Expressway",
                "found_value": "Andheri Flyover, Mumbai",
                "status": "inconsistent",
                "severity": "medium",
                "explanation": "Submitted location differs from incident statement.",
            },
            {
                "finding_type": "time_mismatch",
                "field": "accident_time",
                "expected_value": "23:45",
                "found_value": "14:30",
                "status": "inconsistent",
                "severity": "medium",
                "explanation": "Submitted time differs from incident statement.",
            },
            {
                "finding_type": "third_party_mismatch",
                "field": "third_party_involved",
                "expected_value": "Yes",
                "found_value": "No",
                "status": "inconsistent",
                "severity": "medium",
                "explanation": "Third-party involvement differs from incident statement.",
            },
        ]
        res = risk_service.evaluate_risk(
            findings=findings,
            missing_documents=["fir_report", "incident_photos"],
            category="motor",
            claimed_amount=250000.0,
            estimated_repair_amount=45000.0,
            incident_date="2026-10-20",
            submission_date="2027-01-01",  # 73 days delay (>30)
            third_party_involved=True,
        )
        assert res["amount_ratio"] == 5.56
        assert res["category_breakdown"] == {
            "financial_inconsistencies": 30,
            "cross_document_contradictions": 30,
            "missing_mandatory_documents": 15,
            "submission_delay": 10,
            "identity_inconsistencies": 0,
        }
        assert res["risk_score"] == 85
        assert res["risk_level"] == "High"
        assert res["assessment_complete"] is True
        assert res["recommendation"] == "Refer to SIU for detailed investigation"
        assert res["human_review_required"] is True
        assert sum(f["points"] for f in res["risk_factors"]) == res["risk_score"]


class TestEdgeCasesAndNormalization:
    def test_property_insurance_scoring_and_checks(self):
        extracted = {
            "claim_form": {
                "property_address": "Shop 12, Phoenix Marketcity, Pune",
                "incident_date": "2026-09-14",
                "incident_time": "03:15",
                "incident_location": "Phoenix Marketcity, Pune",
                "damage_description": "Electrical fire and smoke damage in ceiling HVAC duct",
                "document_name": "claim_form",
            },
            "incident_report": {
                "property_address": "Plot 88 Industrial Area, Hadapsar, Pune",
                "incident_date": "14 September 2026",
                "incident_time": "3:20 AM",
                "incident_location": "Phoenix Marketcity Commercial Wing, Pune",
                "damage_description": "Flood inundation from river overflow",
                "document_name": "fire_report.pdf",
            },
        }
        assert len(check_property_dates(extracted)) == 0  # Same date, different format!
        assert len(check_incident_times(extracted, "incident_time")) == 0  # 5 min tolerance!
        assert len(check_incident_locations(extracted, "incident_location")) == 0  # Equivalent!
        addr_findings = check_property_addresses(extracted)
        dmg_findings = check_property_damage_description(extracted)
        assert len(addr_findings) == 1
        assert len(dmg_findings) == 1

        res = risk_service.evaluate_risk(
            findings=addr_findings + dmg_findings,
            missing_documents=["fire_report", "damage_assessment"],
            category="property",
            claimed_amount=150000.0,
            estimated_repair_amount=100000.0,
            incident_date="2026-09-14",
            submission_date="2026-09-18",
            incident_description="Electrical fire",
        )
        assert res["category_breakdown"]["identity_inconsistencies"] == 5
        assert res["category_breakdown"]["cross_document_contradictions"] == 5
        assert res["category_breakdown"]["financial_inconsistencies"] == 5
        assert res["category_breakdown"]["missing_mandatory_documents"] == 15  # incident_report (10) + repair_estimate (5)
        assert res["risk_score"] == 30
        assert res["risk_level"] == "Low"
        assert res["human_review_required"] is True  # Manual review override despite score 30!

    def test_zero_estimated_repair_amount_incomplete(self):
        res = risk_service.evaluate_risk(
            findings=[],
            missing_documents=[],
            claimed_amount=50000.0,
            estimated_repair_amount=0.0,
            incident_date="2026-10-12",
            submission_date="2026-10-15",
        )
        assert res["amount_ratio"] is None
        assert res["assessment_complete"] is False
        assert res["human_review_required"] is True
        assert any("Financial ratio" in r for r in res["incomplete_reasons"])

    def test_missing_financial_information_incomplete(self):
        res = risk_service.evaluate_risk(
            findings=[],
            missing_documents=[],
            claimed_amount=None,
            estimated_repair_amount=45000.0,
            incident_date="2026-10-12",
            submission_date="2026-10-15",
        )
        assert res["amount_ratio"] is None
        assert res["assessment_complete"] is False
        assert res["human_review_required"] is True

    def test_future_incident_date_incomplete(self):
        res = risk_service.evaluate_risk(
            findings=[],
            missing_documents=[],
            claimed_amount=40000.0,
            estimated_repair_amount=45000.0,
            incident_date="2027-02-01",
            submission_date="2027-01-01",
        )
        assert res["submission_delay_days"] == -31
        assert res["assessment_complete"] is False
        assert res["human_review_required"] is True
        assert res["category_breakdown"]["submission_delay"] == 0

    def test_date_time_location_name_normalization(self):
        assert parse_date_safely("2026-10-12") == parse_date_safely("12 October 2026")
        assert parse_date_safely("12/10/2026") == parse_date_safely("12-10-2026")
        assert parse_date_safely("October 12th, 2026") == date(2026, 10, 12)
        assert parse_time_to_minutes("2:30 PM") == parse_time_to_minutes("14:30")
        assert times_differ("14:30", "14:45")[0] is False  # approximate
        assert times_differ("23:45", "14:30")[0] is True
        assert locations_match("Western Express Highway, Andheri Flyover, Mumbai", "Andheri Flyover, Mumbai") is True
        assert locations_match("Pune-Mumbai Expressway", "Andheri Flyover, Mumbai") is False
        assert names_match("Mr. Rajesh Kumar", "rajesh   kumar") is True
        assert names_match("Rajesh Kumar", "Suresh Verma") is False

    def test_duplicate_contradictions_not_double_penalized(self):
        dup_findings = [
            {"finding_type": "date_mismatch", "field": "accident_date", "status": "inconsistent", "severity": "medium", "explanation": "doc1"},
            {"finding_type": "date_mismatch", "field": "accident_date", "status": "inconsistent", "severity": "medium", "explanation": "doc2"},
            {"finding_type": "identity_mismatch", "field": "customer_name", "status": "inconsistent", "severity": "high", "explanation": "name"},
            {"finding_type": "policy_number_mismatch", "field": "policy_number", "status": "inconsistent", "severity": "high", "explanation": "pol"},
        ]
        res = risk_service.evaluate_risk(
            findings=dup_findings,
            missing_documents=["fir", "fir_report", "photo", "incident_photos"],
            category="motor",
            claimed_amount=10000.0,
            estimated_repair_amount=10000.0,
            incident_date="2026-10-12",
            submission_date="2026-10-15",
            fir_applicable=True,
        )
        assert res["category_breakdown"]["cross_document_contradictions"] == 10
        assert res["category_breakdown"]["identity_inconsistencies"] == 5
        assert res["category_breakdown"]["missing_mandatory_documents"] == 15
        assert res["risk_score"] == 30

    def test_optional_documents_and_aliases_not_penalized(self):
        assert normalize_document_type("fir_report", "motor") == "fir"
        assert normalize_document_type("rc_book", "motor") == "rc"
        assert normalize_document_type("incident_photos", "motor") == "photo"
        assert normalize_document_type("accident_photos", "motor") == "photo"
        assert normalize_document_type("damage_assessment", "property") == "repair_estimate"
        assert normalize_document_type("ownership_deed", "property") == "ownership_proof"
        assert normalize_document_type("fire_report", "property") == "incident_report"

        res = risk_service.evaluate_risk(
            findings=[],
            missing_documents=["driving_license", "other", "claim_form", "fir"],
            category="motor",
            claimed_amount=25000.0,
            estimated_repair_amount=25000.0,
            incident_date="2026-10-12",
            submission_date="2026-10-14",
            third_party_involved=False,
        )
        assert res["category_breakdown"]["missing_mandatory_documents"] == 0
        assert res["risk_score"] == 0

    @pytest.mark.parametrize(
        "score,expected_level,expected_cat",
        [(30, "Low", "low"), (31, "Medium", "medium"), (60, "Medium", "medium"), (61, "High", "high")],
    )
    def test_risk_classification_boundaries(self, score, expected_level, expected_cat):
        cat, level, _ = risk_service._classify_risk(score)
        assert cat == expected_cat
        assert level == expected_level

    def test_policy_coverage_kept_separate_from_fraud_risk(self):
        pol_findings = [
            {"finding_type": "expired_policy", "field": "policy_period", "status": "inconsistent", "severity": "high", "explanation": "Policy expired."}
        ]
        res = risk_service.evaluate_risk(
            findings=[],
            policy_findings=pol_findings,
            missing_documents=[],
            claimed_amount=40000.0,
            estimated_repair_amount=45000.0,
            incident_date="2026-10-12",
            submission_date="2026-10-14",
        )
        assert res["risk_score"] == 0
        assert len(res["coverage_issues"]) == 1
        assert res["human_review_required"] is True
        assert "Manual verification" in res["recommendation"]

    def test_agent1_regex_extracts_new_fields(self):
        text = (
            "Incident statement test record\n"
            "Policyholder: Rajesh Kumar\n"
            "Policy number: POL-MOT-2026-9011\n"
            "Vehicle: MH02CB4510\n"
            "Incident date: 12 October 2026\n"
            "Incident time: 14:30\n"
            "Location: Western Express Highway, Andheri Flyover, Mumbai\n"
            "Vehicle collided with a roadside divider. No third-party involvement reported.\n"
            "Total estimated repair amount: INR 45,000\n"
        )
        out = DocumentService.extract_structured_fields_regex("incident_report", text, "motor")
        f = out["fields"]
        assert f["customer_name"] == "Rajesh Kumar"
        assert f["policy_number"] == "POL-MOT-2026-9011"
        assert f["vehicle_registration"] == "MH02CB4510"
        assert f["incident_date"] == "12 October 2026"
        assert f["incident_time"] == "14:30"
        assert "Andheri Flyover" in f["incident_location"]
        assert f["third_party_involved"] is False
        assert f["repair_estimate"] == 45000.0

    def test_legacy_report_compatibility_and_no_ml_terms_in_new_report(self, db_session, test_officer):
        claim = Claim(
            claim_number="CLM-LEGACY-01",
            category="motor",
            customer_name="Legacy User",
            policy_number="POL-OLD-001",
            claim_amount=250000.0,
            estimated_damage_amount=45000.0,
            incident_date=date(2026, 10, 20),
            incident_description="Legacy record",
            created_by_id=test_officer.id,
            created_at=datetime(2027, 1, 1, tzinfo=timezone.utc),
            status="review_required",
        )
        db_session.add(claim)
        db_session.commit()
        db_session.refresh(claim)

        ra = RiskAssessment(
            claim_id=claim.id,
            risk_score=29.5,
            risk_category="low",
            factor_breakdown=[{"rule": "Old Rule", "points": 29.5, "max_points": 30, "reason": "Legacy", "severity": "medium"}],
            explanation="Legacy explanation",
        )
        db_session.add(ra)
        db_session.commit()

        resp = investigation.get_risk_assessment(claim_id=claim.id, db=db_session, current_user=test_officer)
        assert resp["risk_score"] == 29.5
        assert resp["assessment_complete"] is False
        assert resp["human_review_required"] is True

        # New report contains zero Isolation Forest / ML anomaly references
        new_rep = report_service.generate_investigation_report(
            claim_number="CLM-NEW-01",
            category="motor",
            customer_name="New User",
            claim_amount=250000.0,
            policy_findings=[],
            evidence_findings=[],
            risk_score=85,
            risk_category="high",
            missing_documents=["fir", "photo"],
            factor_breakdown=[],
            risk_details={
                "risk_level": "High",
                "assessment_complete": True,
                "amount_ratio": 5.56,
                "submission_delay_days": 73,
                "category_breakdown": {"financial_inconsistencies": 30, "cross_document_contradictions": 30, "missing_mandatory_documents": 15, "submission_delay": 10, "identity_inconsistencies": 0},
                "recommendation": "Refer to SIU for detailed investigation",
                "human_review_required": True,
            },
        )
        joined = " ".join([new_rep["executive_summary"], new_rep["policy_verdict"], new_rep["evidence_verdict"], new_rep["risk_verdict"]]).lower()
        assert "isolation forest" not in joined
        assert "percentile" not in joined
        assert "not a fraud probability" in joined
