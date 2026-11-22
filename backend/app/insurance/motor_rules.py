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
    cleaned = d_str.strip()
    # Strip ordinal suffixes (e.g. 1st, 2nd, 3rd, 15th)
    cleaned = re.sub(r"(\d+)(st|nd|rd|th)\b", r"\1", cleaned, flags=re.I)
    formats = (
        "%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%m/%d/%Y", "%Y/%m/%d",
        "%d %B %Y", "%d %b %Y", "%d-%B-%Y", "%d-%b-%Y",
        "%B %d, %Y", "%b %d, %Y", "%B %d %Y", "%b %d %Y"
    )
    for fmt in formats:
        try:
            return datetime.strptime(cleaned, fmt).date()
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
    
    def _find_amount(d: Dict[str, Any], keys: List[str]) -> Optional[Any]:
        for k in keys:
            if k in d and d[k] is not None:
                return d[k]
        return None

    est_amount = _find_amount(est_data, ["repair_estimate", "estimate_amount", "estimated_damage_amount"])
    inv_amount = _find_amount(inv_data, ["invoice_amount", "repair_amount"])
    
    if est_amount is not None and inv_amount is not None:
        try:
            # Normalize and parse currency
            def _to_float(v: Any) -> Optional[float]:
                if v is None:
                    return None
                if isinstance(v, (int, float)):
                    return float(v)
                s = re.sub(r"[₹Rs\.INR$€,\s]", "", str(v))
                m = re.search(r"\d+(?:\.\d+)?", s)
                return float(m.group(0)) if m else None

            e = _to_float(est_amount)
            i = _to_float(inv_amount)

            if e is None or i is None:
                return findings

            difference = abs(i - e)

            # Edge case: zero or negative baseline estimate
            if e <= 0:
                if i > 0:
                    findings.append({
                        "finding_type": "amount_discrepancy",
                        "field": "repair_cost",
                        "title": "Repair Cost Discrepancy Detected",
                        "expected_value": f"Estimated: ₹{e:,.2f}",
                        "found_value": f"Invoice: ₹{i:,.2f}",
                        "status": "inconsistent",
                        "severity": "high",
                        "explanation": (
                            f"REPAIR COST DISCREPANCY DETECTED\n"
                            f"- Estimated Repair Cost: ₹{e:,.2f}\n"
                            f"- Actual Repair Invoice: ₹{i:,.2f}\n"
                            f"- Absolute Difference: ₹{difference:,.2f}\n"
                            f"- Percentage Difference: N/A (Baseline estimate is zero)\n"
                            f"- Finding: Repair invoice exceeds baseline as invoice submitted without a valid baseline repair estimate.\n"
                            f"- Suggested Action: Request an itemized invoice and supporting repair evidence for verification."
                        ),
                        "evidence_docs": [
                            {"document": est_data.get("document_name", "repair_estimate.pdf"), "page": est_data.get("page", 1), "excerpt": f"Estimated Cost: ₹{e:,.2f}"},
                            {"document": inv_data.get("document_name", "repair_invoice.pdf"), "page": inv_data.get("page", 1), "excerpt": f"Actual Invoice: ₹{i:,.2f}"}
                        ]
                    })
                return findings

            percentage_difference = (difference / e) * 100.0

            # Motor Threshold: Flag if invoice is significantly higher than estimate (> 25% increase and > ₹5,000 difference)
            if i > e * 1.25 and difference > 5000:
                # Severity determination: High if percentage diff >= 50% or absolute difference >= 50,000
                severity = "high" if (percentage_difference >= 50.0 or difference >= 50000.0) else "medium"

                explanation = (
                    f"REPAIR COST DISCREPANCY DETECTED\n"
                    f"- Estimated Repair Cost: ₹{e:,.2f}\n"
                    f"- Actual Repair Invoice: ₹{i:,.2f}\n"
                    f"- Absolute Difference: ₹{difference:,.2f}\n"
                    f"- Percentage Difference: {percentage_difference:.1f}%\n"
                    f"- Finding: Repair invoice exceeds the baseline estimate significantly ({percentage_difference:.1f}% increase).\n"
                    f"- Suggested Action: Request an itemized invoice and supporting repair evidence for verification."
                )

                findings.append({
                    "finding_type": "amount_discrepancy",
                    "field": "repair_cost",
                    "title": "Repair Cost Discrepancy Detected",
                    "expected_value": f"Estimated: ₹{e:,.2f}",
                    "found_value": f"Invoice: ₹{i:,.2f}",
                    "status": "inconsistent",
                    "severity": severity,
                    "explanation": explanation,
                    "evidence_docs": [
                        {"document": est_data.get("document_name", "repair_estimate.pdf"), "page": est_data.get("page", 1), "excerpt": f"Estimated Repair Cost: ₹{e:,.2f}"},
                        {"document": inv_data.get("document_name", "repair_invoice.pdf"), "page": inv_data.get("page", 1), "excerpt": f"Actual Repair Invoice: ₹{i:,.2f}"}
                    ]
                })
        except (ValueError, TypeError):
            pass
    return findings
