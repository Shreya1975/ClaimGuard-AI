import time
from datetime import datetime, date
from typing import Dict, List, Any, Optional
from sqlalchemy.orm import Session

from app.models.claim import Claim
from app.models.document import Document
from app.models.extracted_field import ExtractedField
from app.models.agent_finding import AgentFinding
from app.models.agent_run import AgentRun
from app.models.audit_log import AuditLog
from app.services.ocr_service import OCRService
from app.services.rag_service import rag_service, RAGService
from app.insurance.motor_rules import parse_date_safely
from app.utils.logger import logger

class PolicyValidationAgent:
    """
    Agent 2: Ingests policy document, indexes text chunks in RAG/FAISS,
    retrieves relevant terms, evaluates policy active status vs incident date,
    identifies coverage limits and deductibles, and flags potential exclusions.
    """
    def __init__(self, db: Session):
        self.db = db
        self.agent_name = "Policy Validation Agent"

    def run(self, claim_id: int, extracted_by_doc: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        start_time = time.time()
        logger.info(f"[{self.agent_name}] Running policy verification for Claim ID: {claim_id}")

        claim = self.db.query(Claim).filter(Claim.id == claim_id).first()
        if not claim:
            return {"status": "error", "message": "Claim not found"}

        policy_doc = self.db.query(Document).filter(
            Document.claim_id == claim_id,
            Document.document_type == "policy"
        ).first()

        findings = []
        logs = []
        policy_chunks = []

        # 1. RAG Indexing of Policy if available
        if policy_doc:
            pages = OCRService.extract_text_from_pdf(policy_doc.file_path)
            policy_chunks = RAGService.chunk_policy_text(policy_doc.original_filename, pages)
            logs.append({"step": "rag_indexed", "chunks": len(policy_chunks)})

        # 2. Check Policy Validity Period vs Incident Date
        pol_data = extracted_by_doc.get("policy", {})
        start_date_str = pol_data.get("policy_start_date")
        end_date_str = pol_data.get("policy_expiry_date")

        # Fallback to ExtractedField or linked Policy model
        if policy_doc and (not start_date_str or not end_date_str):
            db_fields = self.db.query(ExtractedField).filter(ExtractedField.document_id == policy_doc.id).all()
            for f in db_fields:
                if f.field_name == "policy_start_date" and not start_date_str:
                    start_date_str = f.field_value
                elif f.field_name == "policy_expiry_date" and not end_date_str:
                    end_date_str = f.field_value

        if not start_date_str and claim.policy and getattr(claim.policy, "start_date", None):
            start_date_str = str(claim.policy.start_date)
        if not end_date_str and claim.policy and getattr(claim.policy, "end_date", None):
            end_date_str = str(claim.policy.end_date)

        incident_d = claim.incident_date

        if end_date_str:
            p_end = parse_date_safely(end_date_str)
            p_start = parse_date_safely(start_date_str) if start_date_str else None

            if p_end and incident_d > p_end:
                finding = {
                    "finding_type": "expired_policy",
                    "field": "policy_period",
                    "expected_value": f"Active through: {p_end}",
                    "found_value": f"Incident date: {incident_d}",
                    "status": "inconsistent",
                    "severity": "high",
                    "explanation": f"Incident occurred on {incident_d}, which is outside the active policy period (expired {p_end}).",
                    "evidence_docs": [{
                        "document": policy_doc.original_filename if policy_doc else "policy.pdf",
                        "page": 1,
                        "excerpt": f"Policy Expiry: {end_date_str}"
                    }]
                }
                findings.append(finding)
            elif p_start and incident_d < p_start:
                finding = {
                    "finding_type": "expired_policy",
                    "field": "policy_period",
                    "expected_value": f"Active from: {p_start}",
                    "found_value": f"Incident date: {incident_d}",
                    "status": "inconsistent",
                    "severity": "high",
                    "explanation": f"Incident occurred on {incident_d}, which is prior to active policy inception date ({p_start}).",
                    "evidence_docs": [{
                        "document": policy_doc.original_filename if policy_doc else "policy.pdf",
                        "page": 1,
                        "excerpt": f"Policy Inception: {start_date_str}"
                    }]
                }
                findings.append(finding)
            elif p_start and p_end:
                finding = {
                    "finding_type": "policy_validity",
                    "field": "policy_period",
                    "expected_value": f"Active: {p_start} to {p_end}",
                    "found_value": f"Incident date: {incident_d}",
                    "status": "verified",
                    "severity": "low",
                    "explanation": f"Incident date {incident_d} falls squarely within active policy coverage period ({p_start} to {p_end}).",
                    "evidence_docs": [{
                        "document": policy_doc.original_filename if policy_doc else "policy.pdf",
                        "page": 1,
                        "excerpt": f"Coverage Active: {p_start} to {p_end}"
                    }]
                }
                findings.append(finding)

        # 3. RAG Retrieval for Exclusions & Coverage Limits
        retrieved_clauses = []
        if policy_chunks:
            # Query for general exclusions and specific incident type
            incident_desc = claim.incident_description or ""
            query = f"exclusions deductibles coverage limits {claim.category} {incident_desc}"
            retrieved_clauses = rag_service.retrieve_relevant_clauses(query, policy_chunks, top_k=3)

            # Analyze retrieved clauses for potential exclusions
            for clause in retrieved_clauses:
                clause_text = clause.get("text", "").lower()
                # Check for flood or water damage exclusion
                if "flood" in incident_desc.lower() and ("flood exclusion" in clause_text or "not liable for loss caused by flood" in clause_text or "water damage excluded" in clause_text):
                    findings.append({
                        "finding_type": "policy_exclusion",
                        "field": "flood_peril",
                        "expected_value": "Peril Coverage",
                        "found_value": "Specific Exclusion Clause Found",
                        "status": "inconsistent",
                        "severity": "high",
                        "explanation": "Policy clause explicitly excludes loss or damage caused by flood, inundation, or natural water rise without optional rider endorsement.",
                        "evidence_docs": [{
                            "document": clause.get("document", "policy.pdf"),
                            "page": clause.get("page", 1),
                            "excerpt": clause.get("text", "")[:250]
                        }]
                    })
                # Check for drunk driving / unlicensed driver exclusion in motor
                elif claim.category == "motor" and "unlicensed" in clause_text and "without valid driving licence" in incident_desc.lower():
                    findings.append({
                        "finding_type": "policy_exclusion",
                        "field": "driver_qualification",
                        "expected_value": "Licensed Driver",
                        "found_value": "Unlicensed Driver Exclusion Clause",
                        "status": "inconsistent",
                        "severity": "high",
                        "explanation": "Policy terms exclude coverage when the vehicle is driven by an individual without an effective driving licence.",
                        "evidence_docs": [{
                            "document": clause.get("document", "policy.pdf"),
                            "page": clause.get("page", 1),
                            "excerpt": clause.get("text", "")[:250]
                        }]
                    })

        # Persist findings to database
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

        logger.info(f"[{self.agent_name}] Policy validation completed in {duration_ms}ms with {len(findings)} findings.")
        return {
            "status": "success",
            "findings": findings,
            "retrieved_clauses": retrieved_clauses
        }
