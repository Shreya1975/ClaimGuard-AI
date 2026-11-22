from datetime import date, datetime
from typing import Dict, List, Any, Optional
import re

def normalize_address(addr: Optional[str]) -> str:
    if not addr:
        return ""
    # Lowercase, strip punctuation, tokenize
    clean = re.sub(r"[^a-zA-Z0-9\s]", " ", addr.lower())
    words = [w for w in clean.split() if len(w) > 2]
    return " ".join(sorted(words))

def check_property_addresses(extracted_by_doc: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    findings = []
    addresses = {}
    
    for doc_type, data in extracted_by_doc.items():
        addr = data.get("property_address") or data.get("address")
        if addr:
            addresses[doc_type] = {
                "raw": addr,
                "norm": normalize_address(addr),
                "doc_name": data.get("document_name", doc_type),
                "page": data.get("page", 1)
            }
            
    if len(addresses) > 1:
        base_doc = list(addresses.keys())[0]
        base_norm_words = set(addresses[base_doc]["norm"].split())
        for doc_type, info in addresses.items():
            if doc_type == base_doc:
                continue
            cur_words = set(info["norm"].split())
            intersection = base_norm_words.intersection(cur_words)
            union = base_norm_words.union(cur_words)
            jaccard = len(intersection) / len(union) if union else 1.0
            
            # If significant difference in key address tokens
            if jaccard < 0.4:
                findings.append({
                    "finding_type": "address_mismatch",
                    "field": "property_address",
                    "expected_value": addresses[base_doc]["raw"],
                    "found_value": info["raw"],
                    "status": "inconsistent",
                    "severity": "high",
                    "explanation": f"Property address mismatch between {base_doc} and {doc_type}. Key address tokens differ significantly.",
                    "evidence_docs": [
                        {"document": addresses[base_doc]["doc_name"], "page": addresses[base_doc]["page"]},
                        {"document": info["doc_name"], "page": info["page"]}
                    ]
                })
    return findings

def check_property_dates(extracted_by_doc: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    findings = []
    dates_found = {}
    
    for doc_type, data in extracted_by_doc.items():
        inc_date_str = data.get("incident_date") or data.get("loss_date")
        if inc_date_str:
            dates_found[doc_type] = {
                "raw": inc_date_str,
                "doc_name": data.get("document_name", doc_type),
                "page": data.get("page", 1)
            }
            
    if len(dates_found) > 1:
        base_doc = list(dates_found.keys())[0]
        base_raw = dates_found[base_doc]["raw"].strip()
        for doc_type, info in dates_found.items():
            if info["raw"].strip() != base_raw:
                findings.append({
                    "finding_type": "date_mismatch",
                    "field": "incident_date",
                    "expected_value": base_raw,
                    "found_value": info["raw"],
                    "status": "inconsistent",
                    "severity": "medium",
                    "explanation": f"Property incident date differs between {base_doc} ({base_raw}) and {doc_type} ({info['raw']}).",
                    "evidence_docs": [
                        {"document": dates_found[base_doc]["doc_name"], "page": dates_found[base_doc]["page"]},
                        {"document": info["doc_name"], "page": info["page"]}
                    ]
                })
    return findings

def check_property_estimate_vs_invoice(extracted_by_doc: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    findings = []
    est_data = extracted_by_doc.get("repair_estimate", {})
    inv_data = extracted_by_doc.get("repair_invoice", {})
    
    def _find_amount(d: Dict[str, Any], keys: List[str]) -> Optional[Any]:
        for k in keys:
            if k in d and d[k] is not None:
                return d[k]
        return None

    est_amount = _find_amount(est_data, ["estimated_damage_amount", "estimate_amount", "repair_estimate"])
    inv_amount = _find_amount(inv_data, ["repair_amount", "invoice_amount"])
    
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
                            f"- Finding: Property repair invoice exceeds baseline as invoice submitted without a valid baseline contractor estimate.\n"
                            f"- Suggested Action: Request an itemized invoice and supporting repair evidence for verification."
                        ),
                        "evidence_docs": [
                            {"document": est_data.get("document_name", "repair_estimate.pdf"), "page": est_data.get("page", 1), "excerpt": f"Estimated Cost: ₹{e:,.2f}"},
                            {"document": inv_data.get("document_name", "repair_invoice.pdf"), "page": inv_data.get("page", 1), "excerpt": f"Actual Invoice: ₹{i:,.2f}"}
                        ]
                    })
                return findings

            percentage_difference = (difference / e) * 100.0

            # Property Threshold: Flag if invoice is significantly higher than estimate (> 30% increase and > ₹10,000 difference)
            if i > e * 1.30 and difference > 10000:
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
