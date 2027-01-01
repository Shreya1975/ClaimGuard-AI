import os
import time
from typing import Dict, List, Any
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.extracted_field import ExtractedField
from app.models.agent_run import AgentRun
from app.models.audit_log import AuditLog
from app.services.ocr_service import OCRService
from app.services.document_service import DocumentService
from app.insurance.document_config import normalize_document_type
from app.utils.logger import logger

class DocumentExtractionAgent:
    """
    Agent 1: Ingests documents, extracts text (PyMuPDF + OCR fallback),
    classifies document types, extracts structured entities, assigns confidence,
    and stores extracted fields.
    """
    def __init__(self, db: Session):
        self.db = db
        self.agent_name = "Document Extraction Agent"

    def run(self, claim_id: int, category: str) -> Dict[str, Any]:
        start_time = time.time()
        logger.info(f"[{self.agent_name}] Starting extraction for Claim ID: {claim_id}")

        docs = self.db.query(Document).filter(Document.claim_id == claim_id).all()
        extracted_by_doc: Dict[str, Dict[str, Any]] = {}
        all_extracted_fields = []
        logs = []

        # Remove prior extracted fields for clean re-run if any
        self.db.query(ExtractedField).filter(ExtractedField.claim_id == claim_id).delete()

        for doc in docs:
            log_entry = f"Processing document: {doc.original_filename}"
            logs.append({"step": "ingest", "doc": doc.original_filename})

            # 1. Extract text and detect scanned pages
            ext = os.path.splitext(doc.file_path)[1].lower()
            if ext == ".pdf":
                pages = OCRService.extract_text_from_pdf(doc.file_path)
            else:
                pages = OCRService.extract_text_from_image(doc.file_path)

            has_ocr = any(p.get("ocr_applied", False) for p in pages)
            if has_ocr:
                doc.is_ocr_applied = True

            # 2. Classify document type using deterministic classifier + alias normalization
            existing_norm = normalize_document_type(doc.document_type, category)
            classified_type = DocumentService.classify_document(doc.original_filename, pages, category)
            if classified_type and classified_type != "other":
                doc.document_type = normalize_document_type(classified_type, category)
                logs.append({"step": "classified", "doc": doc.original_filename, "type": doc.document_type})
            elif existing_norm and existing_norm != "other":
                doc.document_type = existing_norm
                logs.append({"step": "normalized_existing", "doc": doc.original_filename, "type": doc.document_type})
            else:
                doc.document_type = "other"
                logs.append({"step": "classified", "doc": doc.original_filename, "type": doc.document_type})

            # 3. Extract structured entities
            full_text = "\n".join([p.get("text", "") for p in pages])
            extraction_result = DocumentService.extract_fields(doc.document_type, full_text, category)
            fields = extraction_result.get("fields", {})
            confidence = extraction_result.get("confidence", 0.90)

            # Store in database
            doc_data = {
                "document_name": doc.original_filename,
                "document_type": doc.document_type,
                "page": 1,
                **fields
            }
            extracted_by_doc[doc.document_type] = doc_data

            for field_name, val in fields.items():
                if val is not None:
                    db_field = ExtractedField(
                        document_id=doc.id,
                        claim_id=claim_id,
                        field_name=field_name,
                        field_value=str(val),
                        confidence=confidence,
                        source_page=1,
                        validation_status="valid"
                    )
                    self.db.add(db_field)
                    all_extracted_fields.append({
                        "document": doc.original_filename,
                        "field": field_name,
                        "value": str(val),
                        "confidence": confidence
                    })

        self.db.commit()

        duration_ms = int((time.time() - start_time) * 1000)
        # Record agent run
        agent_run = AgentRun(
            claim_id=claim_id,
            agent_name=self.agent_name,
            status="completed",
            execution_time_ms=duration_ms,
            logs=logs
        )
        self.db.add(agent_run)

        # Audit log
        audit = AuditLog(
            claim_id=claim_id,
            action="AGENT_COMPLETED",
            entity_type="AgentRun",
            details={"agent": self.agent_name, "duration_ms": duration_ms, "fields_extracted": len(all_extracted_fields)}
        )
        self.db.add(audit)
        self.db.commit()

        logger.info(f"[{self.agent_name}] Extraction completed in {duration_ms}ms with {len(all_extracted_fields)} fields.")
        return {
            "status": "success",
            "extracted_by_doc": extracted_by_doc,
            "fields_count": len(all_extracted_fields),
            "logs": logs
        }
