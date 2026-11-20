from datetime import date, datetime
from typing import Dict, List, Any, Optional
import re

def normalize_text(text: Optional[str]) -> str:
    if not text:
        return ""
    # remove spaces and punctuation, convert to upper
    return re.sub(r"[^A-Z0-9]", "", text.upper())

def parse_date_safely(d_str: Optional[str]) -> Optional[date]:
    if not d_str:
        return None
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%m/%d/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(d_str.strip(), fmt).date()
        except ValueError:
            pass
    return None

def check_motor_registration_numbers(extracted_by_doc: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    findings = []
    reg_numbers = {}
    
    for doc_type, data in extracted_by_doc.items():
        reg = data.get("vehicle_registration")
        if reg:
            norm = normalize_text(reg)
            reg_numbers[doc_type] = {
                "raw": reg,
                "normalized": norm,
                "doc_name": data.get("document_name", doc_type),
                "page": data.get("page", 1)
            }
            
    if len(reg_numbers) > 1:
        first_norm = None
        first_doc = None
        for doc_type, info in reg_numbers.items():
            if first_norm is None:
                first_norm = info["normalized"]
                first_doc = doc_type
            elif info["normalized"] != first_norm:
                findings.append({
                    "finding_type": "reg_mismatch",
                    "field": "vehicle_registration",
                    "expected_value": reg_numbers[first_doc]["raw"],
                    "found_value": info["raw"],
                    "status": "inconsistent",
                    "severity": "high",
                    "explanation": f"Vehicle registration mismatch between {first_doc} ({reg_numbers[first_doc]['raw']}) and {doc_type} ({info['raw']}).",
                    "evidence_docs": [
                        {"document": reg_numbers[first_doc]["doc_name"], "page": reg_numbers[first_doc]["page"]},
                        {"document": info["doc_name"], "page": info["page"]}
                    ]
                })
    return findings

def check_motor_dates(extracted_by_doc: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    findings = []
    dates_found = {}
    
    for doc_type, data in extracted_by_doc.items():
        acc_date_str = data.get("accident_date") or data.get("incident_date")
        if acc_date_str:
            d = parse_date_safely(acc_date_str)
            if d:
                dates_found[doc_type] = {
                    "raw": acc_date_str,
                    "date": d,
                    "doc_name": data.get("document_name", doc_type),
                    "page": data.get("page", 1)
                }
                
    if len(dates_found) > 1:
        base_doc = list(dates_found.keys())[0]
        base_date = dates_found[base_doc]["date"]
        for doc_type, info in dates_found.items():
            if info["date"] != base_date:
                findings.append({
                    "finding_type": "date_mismatch",
                    "field": "accident_date",
                    "expected_value": str(base_date),
                    "found_value": str(info["date"]),
                    "status": "inconsistent",
                    "severity": "medium",
                    "explanation": f"Incident date differs between {base_doc} ({dates_found[base_doc]['raw']}) and {doc_type} ({info['raw']}).",
                    "evidence_docs": [
                        {"document": dates_found[base_doc]["doc_name"], "page": dates_found[base_doc]["page"]},
                        {"document": info["doc_name"], "page": info["page"]}
                    ]
                })
    return findings

def check_motor_estimate_vs_invoice(extracted_by_doc: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    findings = []
    est_data = extracted_by_doc.get("repair_estimate", {})
    inv_data = extracted_by_doc.get("repair_invoice", {})
    
    est_amount = est_data.get("repair_estimate") or est_data.get("estimate_amount")
    inv_amount = inv_data.get("invoice_amount") or inv_data.get("repair_amount")
    
    if est_amount is not None and inv_amount is not None:
        try:
            e = float(est_amount)
            i = float(inv_amount)
            # Flag if invoice is significantly higher than estimate (> 25% increase)
            if i > e * 1.25 and (i - e) > 5000:
                findings.append({
                    "finding_type": "amount_discrepancy",
                    "field": "repair_amount",
                    "expected_value": f"Approximate estimate: {e:,.2f}",
                    "found_value": f"Billed invoice: {i:,.2f}",
                    "status": "inconsistent",
                    "severity": "medium",
                    "explanation": f"Final repair invoice ({i:,.2f}) exceeds the initial approved repair estimate ({e:,.2f}) by more than 25%. Requires parts/labor verification.",
                    "evidence_docs": [
                        {"document": est_data.get("document_name", "repair_estimate.pdf"), "page": est_data.get("page", 1)},
                        {"document": inv_data.get("document_name", "repair_invoice.pdf"), "page": inv_data.get("page", 1)}
                    ]
                })
        except (ValueError, TypeError):
            pass
    return findings
