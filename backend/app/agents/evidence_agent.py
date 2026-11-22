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

        # Ensure extracted_by_doc is deep-copied or populated from DB if missing documents
        extracted_by_doc = dict(extracted_by_doc)
        docs = self.db.query(Document).filter(Document.claim_id == claim_id).all()
        for d in docs:
            if d.document_type and d.document_type not in extracted_by_doc:
                db_fields = self.db.query(ExtractedField).filter(ExtractedField.document_id == d.id).all()
                if db_fields:
                    field_dict = {f.field_name: f.field_value for f in db_fields}
                    extracted_by_doc[d.document_type] = {
                        "document_name": d.original_filename,
                        "document_type": d.document_type,
                        "page": 1,
                        **field_dict
                    }

        # Fallback for repair estimate from claim.estimated_damage_amount if estimate doc has no amount
        if "repair_estimate" in extracted_by_doc and claim.estimated_damage_amount:
            est_doc = extracted_by_doc["repair_estimate"]
            if not est_doc.get("repair_estimate") and not est_doc.get("estimate_amount"):
                est_doc["estimate_amount"] = claim.estimated_damage_amount
                est_doc["repair_estimate"] = claim.estimated_damage_amount

        # Fallback for claim_form incident_date from claim.incident_date if missing
        if "claim_form" in extracted_by_doc and claim.incident_date:
            if not extracted_by_doc["claim_form"].get("incident_date") and not extracted_by_doc["claim_form"].get("accident_date"):
                extracted_by_doc["claim_form"]["incident_date"] = str(claim.incident_date)
        elif "claim_form" not in extracted_by_doc and claim.incident_date:
            extracted_by_doc["claim_form"] = {
                "document_name": "Claim Application",
                "document_type": "claim_form",
                "incident_date": str(claim.incident_date),
                "page": 1
            }

        findings: List[Dict[str, Any]] = []
        logs = []

        # 1. Check Missing Required Documents
        uploaded_doc_types = set()
        for d in docs:
            uploaded_doc_types.add(d.document_type)

        required_docs = get_required_documents(claim.category)
        missing_docs = [r for r in required_docs if r not in uploaded_doc_types and r != "photo"]

        if missing_docs:
            logs.append({"step": "missing_docs_check", "missing": missing_docs})

        # 2. Check for Duplicate Invoices (both intra-claim duplicates and cross-claim duplicates)
        is_duplicate_invoice = False

        # Query all invoice_number extracted fields for this claim
        claim_invoice_fields = self.db.query(ExtractedField).filter(
            ExtractedField.claim_id == claim_id,
            ExtractedField.field_name == "invoice_number"
        ).all()

        inv_data = extracted_by_doc.get("repair_invoice", {})
        candidate_inv_nums = set()
        if inv_data and inv_data.get("invoice_number"):
            candidate_inv_nums.add(str(inv_data.get("invoice_number")).strip())
        for f in claim_invoice_fields:
            if f.field_value:
                candidate_inv_nums.add(f.field_value.strip())

        # Check 2a: Intra-claim duplicate invoice (multiple documents with the same invoice number)
        inv_doc_map = {}
        for f in claim_invoice_fields:
            if f.field_value:
                val = f.field_value.strip()
                if val not in inv_doc_map:
                    inv_doc_map[val] = []
                inv_doc_map[val].append(f.document_id)

        for inv_num, doc_ids in inv_doc_map.items():
            unique_doc_ids = set(doc_ids)
            if len(unique_doc_ids) > 1:
                is_duplicate_invoice = True
                doc_records = self.db.query(Document).filter(Document.id.in_(list(unique_doc_ids))).all()
                doc_names = [d.original_filename for d in doc_records]
                findings.append({
                    "finding_type": "duplicate_invoice",
                    "field": "invoice_number",
                    "expected_value": "Unique Invoice Identifier",
                    "found_value": f"Duplicate Invoice #{inv_num}",
                    "status": "flagged",
                    "severity": "high",
                    "explanation": f"Duplicate invoice #{inv_num} uploaded across multiple documents ({', '.join(doc_names)}). Potential duplicate billing.",
                    "evidence_docs": [
                        {"document": d.original_filename, "page": 1, "excerpt": f"Invoice No: {inv_num}"} for d in doc_records
                    ]
                })
                break

        # Check 2b: Cross-claim duplicate invoice across historical claims
        if not is_duplicate_invoice:
            for inv_num in candidate_inv_nums:
                hist_match = self.db.query(ExtractedField).filter(
                    ExtractedField.field_name == "invoice_number",
                    ExtractedField.field_value == inv_num,
                    ExtractedField.claim_id != claim_id
                ).first()

                if hist_match:
                    is_duplicate_invoice = True
                    findings.append({
                        "finding_type": "duplicate_invoice",
                        "field": "invoice_number",
                        "expected_value": "Unique Invoice Identifier",
                        "found_value": f"Duplicate Invoice #{inv_num}",
                        "status": "flagged",
                        "severity": "high",
                        "explanation": f"Invoice number '{inv_num}' was previously submitted in Claim #{hist_match.claim_id}. Potential recycled billing.",
                        "evidence_docs": [
                            {"document": inv_data.get("document_name", "repair_invoice.pdf"), "page": 1, "excerpt": f"Invoice No: {inv_num}"}
                        ]
                    })
                    break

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
                title=f.get("title") or f.get("finding_type", "").replace("_", " ").title(),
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
