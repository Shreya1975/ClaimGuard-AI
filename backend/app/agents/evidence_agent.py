import time
from typing import Dict, List, Any
from sqlalchemy.orm import Session

from app.models.claim import Claim
from app.models.document import Document
from app.models.extracted_field import ExtractedField
from app.models.agent_finding import AgentFinding
from app.models.agent_run import AgentRun
from app.models.audit_log import AuditLog
from app.insurance.document_config import get_required_documents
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
from app.utils.logger import logger

class EvidenceVerificationAgent:
    """
    Agent 3: Cross-Document Evidence Verification Agent.
    Reconciles identifiers, dates, addresses, and amounts across all uploaded documents.
    Detects duplicate invoice numbers across historical claims.
    Flags missing mandatory documents.
    """
    def __init__(self, db: Session):
        self.db = db
        self.agent_name = "Cross-Document Evidence Verification Agent"

    def run(self, claim_id: int, extracted_by_doc: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        start_time = time.time()
        logger.info(f"[{self.agent_name}] Verifying evidence across documents for Claim ID: {claim_id}")

        claim = self.db.query(Claim).filter(Claim.id == claim_id).first()
        if not claim:
            return {"status": "error", "message": "Claim not found"}

        findings: List[Dict[str, Any]] = []
        logs = []

        # 1. Check Missing Required Documents
        uploaded_doc_types = set()
        docs = self.db.query(Document).filter(Document.claim_id == claim_id).all()
        for d in docs:
            uploaded_doc_types.add(d.document_type)

        required_docs = get_required_documents(claim.category)
        missing_docs = [r for r in required_docs if r not in uploaded_doc_types and r != "photo"]

        if missing_docs:
            logs.append({"step": "missing_docs_check", "missing": missing_docs})

        # 2. Check for Duplicate Invoices across historical claims
        is_duplicate_invoice = False
        current_inv_num = None
        inv_data = extracted_by_doc.get("repair_invoice", {})
        if inv_data and inv_data.get("invoice_number"):
            current_inv_num = str(inv_data.get("invoice_number")).strip()
            # Query historical extracted fields for matching invoice numbers in different claims
            hist_match = self.db.query(ExtractedField).filter(
                ExtractedField.field_name == "invoice_number",
                ExtractedField.field_value == current_inv_num,
                ExtractedField.claim_id != claim_id
            ).first()

            if hist_match:
                is_duplicate_invoice = True
                findings.append({
                    "finding_type": "duplicate_invoice",
                    "field": "invoice_number",
                    "expected_value": "Unique Invoice Identifier",
                    "found_value": f"Duplicate Invoice #{current_inv_num}",
                    "status": "flagged",
                    "severity": "high",
                    "explanation": f"Invoice number '{current_inv_num}' was previously submitted in Claim #{hist_match.claim_id}. Potential recycled billing.",
                    "evidence_docs": [
                        {"document": inv_data.get("document_name", "repair_invoice.pdf"), "page": 1, "excerpt": f"Invoice No: {current_inv_num}"}
                    ]
                })

        # 3. Domain Specific Checks
        if claim.category == "motor":
            # Check Vehicle Registration
            reg_findings = check_motor_registration_numbers(extracted_by_doc)
            findings.extend(reg_findings)

            # Check Incident Dates
            date_findings = check_motor_dates(extracted_by_doc)
            findings.extend(date_findings)

            # Check Estimate vs Invoice Amount
            amt_findings = check_motor_estimate_vs_invoice(extracted_by_doc)
            findings.extend(amt_findings)

        elif claim.category == "property":
            # Check Property Address
            addr_findings = check_property_addresses(extracted_by_doc)
            findings.extend(addr_findings)

            # Check Incident Dates
            date_findings = check_property_dates(extracted_by_doc)
            findings.extend(date_findings)

            # Check Estimate vs Invoice Amount
            amt_findings = check_property_estimate_vs_invoice(extracted_by_doc)
            findings.extend(amt_findings)

        # 4. Persist findings to database
        for f in findings:
            af = AgentFinding(
                claim_id=claim_id,
                agent_name=self.agent_name,
                finding_type=f["finding_type"],
                field=f["field"],
                expected_value=f.get("expected_value"),
                found_value=f.get("found_value"),
                status=f["status"],
                severity=f["severity"],
                explanation=f["explanation"],
                evidence_docs=f.get("evidence_docs", [])
            )
            self.db.add(af)

        duration_ms = int((time.time() - start_time) * 1000)
        agent_run = AgentRun(
            claim_id=claim_id,
            agent_name=self.agent_name,
            status="completed",
            execution_time_ms=duration_ms,
            logs=logs
        )
        self.db.add(agent_run)
        self.db.commit()

        logger.info(f"[{self.agent_name}] Completed in {duration_ms}ms with {len(findings)} findings.")
        return {
            "status": "success",
            "findings": findings,
            "missing_documents": missing_docs,
            "is_duplicate_invoice": is_duplicate_invoice
        }
