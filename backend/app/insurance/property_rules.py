from typing import Dict, List, Any, Optional
import re

from app.insurance.motor_rules import (
    parse_date_safely,
    parse_currency_safely,
    check_incident_locations,
    check_incident_times,
    _base_doc_key,
)
from app.insurance.risk_config import PROPERTY_ADDRESS_OVERLAP_THRESHOLD


def normalize_address(addr: Optional[str]) -> str:
    if not addr:
        return ""
    clean = re.sub(r"[^a-zA-Z0-9\s]", " ", str(addr).lower())
    words = [w for w in clean.split() if len(w) > 2]
    return " ".join(sorted(words))


def check_property_addresses(extracted_by_doc: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    findings = []
    addresses = {}

    for doc_type, data in extracted_by_doc.items():
        addr = data.get("property_address") or data.get("address")
        if addr and str(addr).strip():
            addresses[doc_type] = {
                "raw": str(addr).strip(),
                "norm": normalize_address(addr),
                "doc_name": data.get("document_name", doc_type),
                "page": data.get("page", 1),
            }

    if len(addresses) > 1:
        base_doc = _base_doc_key(addresses)
        base_norm_words = set(addresses[base_doc]["norm"].split())
        for doc_type, info in addresses.items():
            if doc_type == base_doc:
                continue
            cur_words = set(info["norm"].split())
            intersection = base_norm_words.intersection(cur_words)
            union = base_norm_words.union(cur_words)
            jaccard = len(intersection) / len(union) if union else 1.0

            if jaccard < PROPERTY_ADDRESS_OVERLAP_THRESHOLD:
                findings.append({
                    "finding_type": "address_mismatch",
                    "field": "property_address",
                    "expected_value": addresses[base_doc]["raw"],
                    "found_value": info["raw"],
                    "source_document": info["doc_name"],
                    "status": "inconsistent",
                    "severity": "high",
                    "explanation": (
                        f"Property address mismatch between {addresses[base_doc]['doc_name']} "
                        f"('{addresses[base_doc]['raw']}') and {info['doc_name']} ('{info['raw']}')."
                    ),
                    "evidence_docs": [
                        {"document": addresses[base_doc]["doc_name"], "page": addresses[base_doc]["page"]},
                        {"document": info["doc_name"], "page": info["page"]},
                    ],
                })
    return findings


def check_property_dates(extracted_by_doc: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    findings = []
    dates_found = {}

    for doc_type, data in extracted_by_doc.items():
        inc_date_str = data.get("incident_date") or data.get("loss_date")
        if inc_date_str:
            parsed = parse_date_safely(inc_date_str)
            if parsed:
                dates_found[doc_type] = {
                    "raw": str(inc_date_str).strip(),
                    "date": parsed,
                    "doc_name": data.get("document_name", doc_type),
                    "page": data.get("page", 1),
                }

    if len(dates_found) > 1:
        base_doc = _base_doc_key(dates_found)
        base_date = dates_found[base_doc]["date"]
        for doc_type, info in dates_found.items():
            if doc_type == base_doc:
                continue
            if info["date"] != base_date:
                findings.append({
                    "finding_type": "date_mismatch",
                    "field": "incident_date",
                    "expected_value": str(base_date),
                    "found_value": str(info["date"]),
                    "source_document": info["doc_name"],
                    "status": "inconsistent",
                    "severity": "medium",
                    "explanation": (
                        f"Property incident date differs between {dates_found[base_doc]['doc_name']} "
                        f"({base_date}) and {info['doc_name']} ({info['raw']} / {info['date']})."
                    ),
                    "evidence_docs": [
                        {"document": dates_found[base_doc]["doc_name"], "page": dates_found[base_doc]["page"]},
                        {"document": info["doc_name"], "page": info["page"]},
                    ],
                })
    return findings


_PROPERTY_PERIL_GROUPS = {
    "fire": {"fire", "smoke", "burn", "short-circuit", "short circuit", "electrical", "flame", "blaze", "explosion"},
    "water": {"flood", "inundation", "water", "leak", "leakage", "sprinkler", "monsoon", "seepage", "pipe"},
    "theft": {"theft", "burglary", "stolen", "robbery", "break-in", "break in", "vandalism"},
    "storm": {"storm", "cyclone", "wind", "hail", "lightning", "hurricane"},
}


def check_property_damage_description(extracted_by_doc: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Detects clear peril/damage contradictions in property insurance documents
    without flagging harmless wording or phrasing differences.
    """
    findings = []
    descs = {}
    for doc_type, data in extracted_by_doc.items():
        desc = data.get("damage_description")
        if desc and len(str(desc).strip()) >= 8:
            descs[doc_type] = {
                "raw": str(desc).strip(),
                "doc_name": data.get("document_name", doc_type),
                "page": data.get("page", 1),
            }

    if len(descs) < 2:
        return findings

    def _perils(text: str) -> set:
        low = text.lower()
        matched = set()
        for peril, kws in _PROPERTY_PERIL_GROUPS.items():
            if any(kw in low for kw in kws):
                matched.add(peril)
        return matched

    base_doc = _base_doc_key(descs)
    base_perils = _perils(descs[base_doc]["raw"])
    if not base_perils:
        return findings

    for doc_type, info in descs.items():
        if doc_type == base_doc:
            continue
        cur_perils = _perils(info["raw"])
        # Flag only when both explicitly describe distinct, non-overlapping peril types
        if cur_perils and base_perils.isdisjoint(cur_perils):
            findings.append({
                "finding_type": "damage_description_mismatch",
                "field": "damage_description",
                "expected_value": descs[base_doc]["raw"][:120],
                "found_value": info["raw"][:120],
                "source_document": info["doc_name"],
                "status": "inconsistent",
                "severity": "medium",
                "explanation": (
                    f"Damage peril mismatch: {descs[base_doc]['doc_name']} describes "
                    f"{', '.join(sorted(base_perils))} damage whereas {info['doc_name']} describes "
                    f"{', '.join(sorted(cur_perils))} damage."
                ),
                "evidence_docs": [
                    {"document": descs[base_doc]["doc_name"], "page": descs[base_doc]["page"]},
                    {"document": info["doc_name"], "page": info["page"]},
                ],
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
        e = parse_currency_safely(est_amount)
        i = parse_currency_safely(inv_amount)
        if e is None or i is None:
            return findings

        difference = abs(i - e)

        if e <= 0:
            if i > 0:
                findings.append({
                    "finding_type": "amount_discrepancy",
                    "field": "repair_cost",
                    "title": "Repair Cost Discrepancy Detected",
                    "expected_value": f"Estimated: ₹{e:,.2f}",
                    "found_value": f"Invoice: ₹{i:,.2f}",
                    "source_document": inv_data.get("document_name", "repair_invoice.pdf"),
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
                        {"document": inv_data.get("document_name", "repair_invoice.pdf"), "page": inv_data.get("page", 1), "excerpt": f"Actual Invoice: ₹{i:,.2f}"},
                    ],
                })
            return findings

        percentage_difference = (difference / e) * 100.0

        # Property Threshold: Flag if invoice is significantly higher than estimate (> 30% increase and > ₹10,000 difference)
        if i > e * 1.30 and difference > 10000:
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
                "source_document": inv_data.get("document_name", "repair_invoice.pdf"),
                "status": "inconsistent",
                "severity": severity,
                "explanation": explanation,
                "evidence_docs": [
                    {"document": est_data.get("document_name", "repair_estimate.pdf"), "page": est_data.get("page", 1), "excerpt": f"Estimated Repair Cost: ₹{e:,.2f}"},
                    {"document": inv_data.get("document_name", "repair_invoice.pdf"), "page": inv_data.get("page", 1), "excerpt": f"Actual Repair Invoice: ₹{i:,.2f}"},
                ],
            })
    return findings
