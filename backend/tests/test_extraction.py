import os
import pytest
from app.services.ocr_service import OCRService
from app.services.document_service import DocumentService

SAMPLE_PDF = os.path.abspath(os.path.join(
    os.path.dirname(__file__), "..", "..", "sample_data", "motor", "CASE_M01_COMPLETE", "policy.pdf"
))

def test_pdf_text_extraction():
    if not os.path.exists(SAMPLE_PDF):
        pytest.skip("Sample PDF not found")
    pages = OCRService.extract_text_from_pdf(SAMPLE_PDF)
    assert len(pages) >= 1
    assert "page" in pages[0]
    assert "text" in pages[0]
    assert len(pages[0]["text"]) > 20
    assert "MOTOR COMPREHENSIVE POLICY" in pages[0]["text"]

def test_document_classification():
    # Classification by keyword content
    pages = [{"page": 1, "text": "POLICE FIRST INFORMATION REPORT (FIR) STATION DIARY"}]
    doc_type = DocumentService.classify_document("police_report.pdf", pages, "motor")
    assert doc_type == "fir"

    pages = [{"page": 1, "text": "CERTIFICATE OF REGISTRATION FORM 23 CHASSIS NUMBER"}]
    doc_type = DocumentService.classify_document("registration.pdf", pages, "motor")
    assert doc_type == "rc"

    pages = [{"page": 1, "text": "FINAL TAX INVOICE BILL OF SUPPLY TOTAL INVOICE AMOUNT"}]
    doc_type = DocumentService.classify_document("tax_bill.pdf", pages, "motor")
    assert doc_type == "repair_invoice"

    pages = [{"page": 1, "text": "REGISTERED TITLE DEED / LEASE CONVEYANCE SUB-REGISTRAR"}]
    doc_type = DocumentService.classify_document("ownership.pdf", pages, "property")
    assert doc_type == "ownership_proof"

def test_regex_structured_entity_extraction():
    text = """
    Name of Insured: Rajesh Kumar
    Policy Number: POL-MOT-2026-9011
    Registration No: MH02CB4510
    Accident Date: 12-10-2026
    Total Invoice Amount: INR 43,500.00
    Invoice No: INV-M-101
    """
    res = DocumentService.extract_structured_fields_regex("repair_invoice", text, "motor")
    fields = res.get("fields", {})
    assert fields.get("customer_name") == "Rajesh Kumar"
    assert fields.get("policy_number") == "POL-MOT-2026-9011"
    assert fields.get("vehicle_registration") == "MH02CB4510"
    assert fields.get("invoice_number") == "INV-M-101"
    assert fields.get("invoice_amount") == 43500.0
