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
    
    est_amount = est_data.get("estimated_damage_amount") or est_data.get("estimate_amount")
    inv_amount = inv_data.get("repair_amount") or inv_data.get("invoice_amount")
    
    if est_amount is not None and inv_amount is not None:
        try:
            e = float(est_amount)
            i = float(inv_amount)
            if i > e * 1.30 and (i - e) > 10000:
                findings.append({
                    "finding_type": "amount_discrepancy",
                    "field": "repair_amount",
                    "expected_value": f"Original estimate: {e:,.2f}",
                    "found_value": f"Total repair invoice: {i:,.2f}",
                    "status": "inconsistent",
                    "severity": "medium",
                    "explanation": f"Property repair invoice exceeds initial estimate by {((i-e)/e)*100:.1f}%. Requires contractor line-item breakdown.",
                    "evidence_docs": [
                        {"document": est_data.get("document_name", "repair_estimate.pdf"), "page": est_data.get("page", 1)},
                        {"document": inv_data.get("document_name", "repair_invoice.pdf"), "page": inv_data.get("page", 1)}
                    ]
                })
        except (ValueError, TypeError):
            pass
    return findings
