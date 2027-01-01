import time
from typing import Dict, List, Any, Set
from sqlalchemy.orm import Session

from app.models.claim import Claim
from app.models.document import Document
from app.models.extracted_field import ExtractedField
from app.models.agent_finding import AgentFinding
from app.models.agent_run import AgentRun
from app.insurance.document_config import (
    normalize_document_type,
    is_fir_or_incident_report_applicable,
)
from app.insurance.motor_rules import (
    check_motor_registration_numbers,
    check_motor_dates,
    check_motor_estimate_vs_invoice,
    check_policyholder_identity,
    check_incident_times,
    check_incident_locations,
    check_third_party_involvement,
)
from app.insurance.property_rules import (
    check_property_addresses,
    check_property_dates,
    check_property_estimate_vs_invoice,
    check_property_damage_description,
)
from app.utils.logger import logger


def _deduplicate_findings(findings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Deduplicates verified contradictions by (finding_type, field) so a mismatch
    appearing in multiple documents is reported once with merged evidence citations.
    """
    deduped: Dict[tuple, Dict[str, Any]] = {}
    for f in findings:
        key = (f.get("finding_type", ""), f.get("field", ""))
        if key not in deduped:
            copy_f = dict(f)
            copy_f["evidence_docs"] = list(f.get("evidence_docs", []))
            deduped[key] = copy_f
        else:
            existing_docs = deduped[key]["evidence_docs"]
            seen_names = {ev.get("document") for ev in existing_docs if isinstance(ev, dict)}
            for ev in f.get("evidence_docs", []):
                if isinstance(ev, dict) and ev.get("document") not in seen_names:
                    existing_docs.append(ev)
                    seen_names.add(ev.get("document"))
    return list(deduped.values())


class EvidenceVerificationAgent:
    """
    Agent 3: Cross-Document Consistency Agent.
    Normalizes and reconciles submitted claim details and extracted document entities
    across motor and property insurance claims.
    Detects duplicate invoices and missing mandatory documents using normalized type aliases.
    """
    def __init__(self, db: Session):
        self.db = db
        self.agent_name = "Cross-Document Consistency Agent"

    def run(self, claim_id: int, extracted_by_doc: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        start_time = time.time()
        logger.info(f"[{self.agent_name}] Verifying evidence across documents for Claim ID: {claim_id}")

        claim = self.db.query(Claim).filter(Claim.id == claim_id).first()
        if not claim:
            return {"status": "error", "message": "Claim not found"}

        category = (claim.category or "motor").lower().strip()

        # Normalize keys in extracted_by_doc using centralized alias mapping
        normalized_extracted: Dict[str, Dict[str, Any]] = {}
        for k, v in (extracted_by_doc or {}).items():
            norm_key = normalize_document_type(k, category)
            normalized_extracted[norm_key] = dict(v)

        # Populate any missing documents from DB ExtractedField records
        docs = self.db.query(Document).filter(Document.claim_id == claim_id).all()
        uploaded_doc_types: Set[str] = set()
        for d in docs:
            norm_type = normalize_document_type(d.document_type, category)
            uploaded_doc_types.add(norm_type)
            if norm_type not in normalized_extracted:
                db_fields = self.db.query(ExtractedField).filter(ExtractedField.document_id == d.id).all()
                if db_fields:
                    field_dict = {f.field_name: f.field_value for f in db_fields}
                    normalized_extracted[norm_type] = {
                        "document_name": d.original_filename,
                        "document_type": norm_type,
                        "page": 1,
                        **field_dict,
                    }

        # Populate submitted claim details into the claim_form baseline so submitted FNOL
        # values are directly reconciled against all supporting documents.
        details = claim.details if isinstance(claim.details, dict) else {}
        claim_baseline = dict(normalized_extracted.get("claim_form", {}))
        claim_baseline.setdefault("document_name", "Digital FNOL Claim Submission")
        claim_baseline.setdefault("document_type", "claim_form")
        claim_baseline.setdefault("page", 1)

        if claim.customer_name and not claim_baseline.get("customer_name"):
            claim_baseline["customer_name"] = claim.customer_name
        if claim.policy_number and not claim_baseline.get("policy_number"):
            claim_baseline["policy_number"] = claim.policy_number
        if claim.incident_date and not claim_baseline.get("incident_date") and not claim_baseline.get("accident_date"):
            claim_baseline["incident_date"] = str(claim.incident_date)
            claim_baseline["accident_date"] = str(claim.incident_date)
        if claim.incident_time and not claim_baseline.get("incident_time") and not claim_baseline.get("accident_time"):
            claim_baseline["incident_time"] = str(claim.incident_time)
            claim_baseline["accident_time"] = str(claim.incident_time)
        if claim.incident_location and not claim_baseline.get("incident_location") and not claim_baseline.get("accident_location"):
            claim_baseline["incident_location"] = str(claim.incident_location)
            claim_baseline["accident_location"] = str(claim.incident_location)
        if claim.third_party_involved is not None and claim_baseline.get("third_party_involved") is None:
            claim_baseline["third_party_involved"] = bool(claim.third_party_involved)
        if category == "motor" and details.get("vehicle_registration") and not claim_baseline.get("vehicle_registration"):
            claim_baseline["vehicle_registration"] = str(details["vehicle_registration"])
        if category == "property":
            prop_addr = details.get("property_address") or claim.incident_location
            if prop_addr and not claim_baseline.get("property_address"):
                claim_baseline["property_address"] = str(prop_addr)
            if claim.incident_description and not claim_baseline.get("damage_description"):
                claim_baseline["damage_description"] = str(claim.incident_description)

        normalized_extracted["claim_form"] = claim_baseline

        # Fallback for repair estimate amount if estimate doc exists without extracted amount
        if "repair_estimate" in normalized_extracted and claim.estimated_damage_amount:
            est_doc = normalized_extracted["repair_estimate"]
            if not est_doc.get("repair_estimate") and not est_doc.get("estimate_amount"):
                est_doc["estimate_amount"] = claim.estimated_damage_amount
                est_doc["repair_estimate"] = claim.estimated_damage_amount

        findings: List[Dict[str, Any]] = []
        logs = []

        # 1. Domain-Specific Cross-Document Consistency Checks
        # Policyholder name & policy number (applies to both motor and property)
        findings.extend(check_policyholder_identity(normalized_extracted))

        if category == "motor":
            findings.extend(check_motor_registration_numbers(normalized_extracted))
            findings.extend(check_motor_dates(normalized_extracted))
            findings.extend(check_incident_times(normalized_extracted, field_name="accident_time"))
            findings.extend(check_incident_locations(normalized_extracted, field_name="accident_location"))
            findings.extend(check_third_party_involvement(normalized_extracted))
            findings.extend(check_motor_estimate_vs_invoice(normalized_extracted))
        elif category == "property":
            findings.extend(check_property_addresses(normalized_extracted))
            findings.extend(check_property_dates(normalized_extracted))
            findings.extend(check_incident_times(normalized_extracted, field_name="incident_time"))
            findings.extend(check_incident_locations(normalized_extracted, field_name="incident_location"))
            findings.extend(check_property_damage_description(normalized_extracted))
            findings.extend(check_property_estimate_vs_invoice(normalized_extracted))

        # 2. Check for Duplicate Invoices (intra-claim and cross-claim)
        is_duplicate_invoice = False
        claim_invoice_fields = self.db.query(ExtractedField).filter(
            ExtractedField.claim_id == claim_id,
            ExtractedField.field_name == "invoice_number",
        ).all()

        inv_data = normalized_extracted.get("repair_invoice", {})
        candidate_inv_nums = set()
        if inv_data and inv_data.get("invoice_number"):
            candidate_inv_nums.add(str(inv_data.get("invoice_number")).strip())
        for f in claim_invoice_fields:
            if f.field_value:
                candidate_inv_nums.add(f.field_value.strip())

        inv_doc_map: Dict[str, List[int]] = {}
        for f in claim_invoice_fields:
            if f.field_value:
                val = f.field_value.strip()
                inv_doc_map.setdefault(val, []).append(f.document_id)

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
                    "source_document": doc_names[0] if doc_names else "repair_invoice.pdf",
                    "status": "flagged",
                    "severity": "high",
                    "explanation": f"Duplicate invoice #{inv_num} uploaded across multiple documents ({', '.join(doc_names)}). Potential duplicate billing.",
                    "evidence_docs": [
                        {"document": d.original_filename, "page": 1, "excerpt": f"Invoice No: {inv_num}"} for d in doc_records
                    ],
                })
                break

        if not is_duplicate_invoice:
            for inv_num in candidate_inv_nums:
                hist_match = self.db.query(ExtractedField).filter(
                    ExtractedField.field_name == "invoice_number",
                    ExtractedField.field_value == inv_num,
                    ExtractedField.claim_id != claim_id,
                ).first()
                if hist_match:
                    is_duplicate_invoice = True
                    src_name = inv_data.get("document_name", "repair_invoice.pdf")
                    findings.append({
                        "finding_type": "duplicate_invoice",
                        "field": "invoice_number",
                        "expected_value": "Unique Invoice Identifier",
                        "found_value": f"Duplicate Invoice #{inv_num}",
                        "source_document": src_name,
                        "status": "flagged",
                        "severity": "high",
                        "explanation": f"Invoice number '{inv_num}' was previously submitted in Claim #{hist_match.claim_id}. Potential recycled billing.",
                        "evidence_docs": [
                            {"document": src_name, "page": 1, "excerpt": f"Invoice No: {inv_num}"}
                        ],
                    })
                    break

        # Deduplicate verified findings so duplicate mentions are never double-penalized
        findings = _deduplicate_findings(findings)

        # 3. Check Missing Mandatory Documents (using normalized aliases & applicability rules)
        has_tp_mismatch = any(f.get("finding_type") == "third_party_mismatch" for f in findings)
        fir_applicable = is_fir_or_incident_report_applicable(
            category=category,
            third_party_involved=bool(claim.third_party_involved),
            claim_amount=claim.claim_amount,
            has_third_party_mismatch=has_tp_mismatch,
            incident_description=claim.incident_description or "",
        )

        # Digital FNOL satisfies claim_form requirement when structured claim details exist
        has_digital_fnol = bool(claim.customer_name and claim.policy_number and claim.incident_date)
        if has_digital_fnol:
            uploaded_doc_types.add("claim_form")

        missing_docs: List[str] = []
        if category == "motor":
            if fir_applicable and "fir" not in uploaded_doc_types:
                missing_docs.append("fir")
            if "repair_estimate" not in uploaded_doc_types:
                missing_docs.append("repair_estimate")
            if "photo" not in uploaded_doc_types:
                missing_docs.append("photo")
            if "rc" not in uploaded_doc_types:
                missing_docs.append("rc")
            if "policy" not in uploaded_doc_types:
                missing_docs.append("policy")
        elif category == "property":
            if fir_applicable and "incident_report" not in uploaded_doc_types:
                missing_docs.append("incident_report")
            if "repair_estimate" not in uploaded_doc_types:
                missing_docs.append("repair_estimate")
            if "photo" not in uploaded_doc_types:
                missing_docs.append("photo")
            if "ownership_proof" not in uploaded_doc_types:
                missing_docs.append("ownership_proof")
            if "policy" not in uploaded_doc_types:
                missing_docs.append("policy")

        if missing_docs:
            logs.append({"step": "missing_docs_check", "missing": missing_docs, "fir_applicable": fir_applicable})

        # 4. Persist findings to database
        for f in findings:
            af = AgentFinding(
                claim_id=claim_id,
                agent_name=self.agent_name,
                title=f.get("title") or f.get("finding_type", "").replace("_", " ").title(),
                finding_type=f["finding_type"],
                field=f["field"],
                expected_value=str(f["expected_value"]) if f.get("expected_value") is not None else None,
                found_value=str(f["found_value"]) if f.get("found_value") is not None else None,
                status=f["status"],
                severity=f["severity"],
                explanation=f["explanation"],
                evidence_docs=f.get("evidence_docs", []),
            )
            self.db.add(af)

        duration_ms = int((time.time() - start_time) * 1000)
        agent_run = AgentRun(
            claim_id=claim_id,
            agent_name=self.agent_name,
            status="completed",
            execution_time_ms=duration_ms,
            logs=logs,
        )
        self.db.add(agent_run)
        self.db.commit()

        logger.info(f"[{self.agent_name}] Completed in {duration_ms}ms with {len(findings)} findings and {len(missing_docs)} missing docs.")
        return {
            "status": "success",
            "findings": findings,
            "missing_documents": missing_docs,
            "is_duplicate_invoice": is_duplicate_invoice,
            "fir_applicable": fir_applicable,
        }
