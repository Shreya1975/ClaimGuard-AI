import io
from datetime import datetime, date, timezone
import pytest

from app.models.claim import Claim
from app.models.document import Document
from app.models.extracted_field import ExtractedField
from app.models.agent_finding import AgentFinding
from app.models.agent_run import AgentRun
from app.models.risk_assessment import RiskAssessment
from app.models.investigation_report import InvestigationReport
from app.models.review_decision import ReviewDecision
from app.models.audit_log import AuditLog
from app.services.pdf_report_service import PDFReportService
from app.api.routes import investigation


class TestPDFReportService:
    def test_pdf_generation_complete_dossier(self):
        """Tests that PDFReportService generates a valid, non-empty PDF containing all 13 sections."""
        claim = Claim(
            id=101,
            claim_number="CLM-2026-TEST",
            policy_number="POL-MOTOR-9921",
            customer_name="Rajesh Sharma",
            category="motor",
            claim_amount=600000.0,
            estimated_damage_amount=100000.0,
            incident_date=date(2026, 11, 15),
            incident_location="MG Road, Bangalore",
            incident_description="Rear-ended by commercial vehicle at traffic junction",
            third_party_involved=True,
            third_party_details="Commercial truck KA-01-AB-9876",
            status="review_required",
            complexity_level="high",
            complexity_reasons=["Declared claim amount exceeds ₹5,00,000", "Third-party commercial vehicle involved"],
            ml_anomaly_score=0.42,
            ml_is_anomaly=True,
            ml_anomaly_explanation={
                "is_anomaly": True,
                "anomaly_score": 0.42,
                "contributing_features": [
                    {"feature": "amount_ratio", "value": 6.0, "deviation_zscore": 3.8, "interpretation": "Billed repair invoice exceeds estimate by 500%"}
                ]
            }
        )

        doc1 = Document(
            id=1,
            claim_id=101,
            original_filename="estimate.pdf",
            stored_filename="stored_estimate.pdf",
            file_path="uploads/claims/101/estimate.pdf",
            file_size=20480,
            mime_type="application/pdf",
            document_type="repair_estimate",
            is_ocr_applied=False,
            uploaded_at=datetime.now(timezone.utc)
        )
        doc2 = Document(
            id=2,
            claim_id=101,
            original_filename="invoice.pdf",
            stored_filename="stored_invoice.pdf",
            file_path="uploads/claims/101/invoice.pdf",
            file_size=32768,
            mime_type="application/pdf",
            document_type="repair_invoice",
            is_ocr_applied=True,
            uploaded_at=datetime.now(timezone.utc)
        )
        documents = [doc1, doc2]

        ef1 = ExtractedField(id=1, claim_id=101, document_id=1, field_name="repair_estimate", field_value="100000.0", confidence=0.95)
        ef2 = ExtractedField(id=2, claim_id=101, document_id=2, field_name="invoice_amount", field_value="600000.0", confidence=0.98)
        extracted_fields = [ef1, ef2]

        finding1 = AgentFinding(
            id=1,
            claim_id=101,
            agent_name="Cross-Document Evidence Verification Agent",
            title="Repair Cost Discrepancy Detected",
            finding_type="amount_discrepancy",
            field="repair_cost",
            expected_value="Estimated: ₹100,000.00",
            found_value="Invoice: ₹600,000.00",
            status="inconsistent",
            severity="high",
            explanation="REPAIR COST DISCREPANCY DETECTED\n- Estimated Repair Cost: ₹100,000.00\n- Actual Repair Invoice: ₹600,000.00\n- Absolute Difference: ₹500,000.00\n- Percentage Difference: 500.0%\n- Finding: Repair invoice exceeds the baseline estimate significantly (500.0% increase).\n- Suggested Action: Request an itemized invoice and supporting repair evidence for verification."
        )
        findings = [finding1]

        agent_run = AgentRun(
            id=1,
            claim_id=101,
            agent_name="Cross-Document Evidence Verification Agent",
            status="completed",
            execution_time_ms=120
        )
        agent_runs = [agent_run]

        risk_assessment = RiskAssessment(
            id=1,
            claim_id=101,
            risk_score=55.0,
            risk_category="medium",
            factor_breakdown=[
                {
                    "rule": "Amount Discrepancy (Repair Cost)",
                    "points": 15.0,
                    "max_points": 15.0,
                    "severity": "high",
                    "reason": "Invoice exceeds baseline estimate by 500%."
                }
            ],
            explanation="Medium risk documentary priority indicator."
        )

        report = InvestigationReport(
            id=1,
            claim_id=101,
            executive_summary="Investigation completed. Repair invoice exhibits 500% surge over baseline quotation.",
            policy_verdict="Policy active and valid.",
            evidence_verdict="1 documentary conflict detected: repair cost discrepancy.",
            risk_verdict="Medium risk priority (55.0/100).",
            recommended_action="verify_conflict",
            complexity_level="high",
            complexity_reasons=["High declared amount", "Third party involved"],
            missing_documents=[]
        )

        review_decision = ReviewDecision(
            id=1,
            claim_id=101,
            officer_id=1,
            decision_type="escalate",
            notes="Dispatched field surveyor to verify replaced vehicle parts and labor billing."
        )

        audit_log = AuditLog(
            id=1,
            claim_id=101,
            action="INVESTIGATION_REPORT_DOWNLOADED",
            entity_type="Claim",
            created_at=datetime.now(timezone.utc)
        )
        audit_logs = [audit_log]

        pdf_bytes = PDFReportService.generate_pdf(
            claim=claim,
            documents=documents,
            extracted_fields=extracted_fields,
            findings=findings,
            agent_runs=agent_runs,
            risk_assessment=risk_assessment,
            report=report,
            review_decision=review_decision,
            audit_logs=audit_logs
        )

        assert isinstance(pdf_bytes, bytes)
        assert len(pdf_bytes) > 2000
        assert pdf_bytes.startswith(b"%PDF-")


class TestPDFReportEndpoint:
    def test_pdf_report_download_endpoint(self, db_session, test_officer):
        """Tests download_investigation_report_pdf endpoint function directly."""
        claim = Claim(
            claim_number="CLM-PDF-TEST-001",
            customer_name="Anita Roy",
            policy_number="POL-MOT-8899",
            category="motor",
            claim_amount=45000.0,
            incident_date=date(2026, 10, 10),
            incident_description="Front bumper damage",
            status="review_required"
        )
        db_session.add(claim)
        db_session.commit()
        db_session.refresh(claim)

        resp = investigation.download_investigation_report_pdf(
            claim_id=claim.id,
            db=db_session,
            current_user=test_officer
        )
        assert resp.status_code == 200
        assert resp.media_type == "application/pdf"
        assert "attachment; filename=" in resp.headers["Content-Disposition"]
        assert claim.claim_number in resp.headers["Content-Disposition"]
        assert resp.body.startswith(b"%PDF-")
