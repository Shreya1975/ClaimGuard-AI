from datetime import date, datetime
from typing import Dict, List, Any, Optional, Tuple
import re

from app.insurance.risk_config import (
    INCIDENT_TIME_TOLERANCE_MINUTES,
    LOCATION_MATCH_OVERLAP_THRESHOLD,
)


def normalize_text(text: Optional[str]) -> str:
    if not text:
        return ""
    return re.sub(r"[^A-Z0-9]", "", str(text).upper())


def normalize_name(name: Optional[str]) -> str:
    if not name:
        return ""
    cleaned = str(name).lower().strip()
    cleaned = re.sub(r"\b(?:mr|mrs|ms|miss|dr|prof|shri|smt)\.?\b", " ", cleaned)
    cleaned = re.sub(r"[^a-z0-9\s]", " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def names_match(name_a: str, name_b: str) -> bool:
    na = normalize_name(name_a)
    nb = normalize_name(name_b)
    if not na or not nb:
        return True
    if na == nb:
        return True
    tokens_a = [t for t in na.split() if len(t) > 1]
    tokens_b = [t for t in nb.split() if len(t) > 1]
    if not tokens_a or not tokens_b:
        return na == nb
    # Allow middle name / initial difference when first and last match
    if len(tokens_a) >= 2 and len(tokens_b) >= 2:
        if tokens_a[0] == tokens_b[0] and tokens_a[-1] == tokens_b[-1]:
            return True
    # Subset match for truncated OCR names (only if >= 2 tokens)
    set_a, set_b = set(tokens_a), set(tokens_b)
    if min(len(set_a), len(set_b)) >= 2 and (set_a.issubset(set_b) or set_b.issubset(set_a)):
        return True
    return False


def parse_date_safely(d_str: Optional[Any]) -> Optional[date]:
    if not d_str:
        return None
    if isinstance(d_str, date) and not isinstance(d_str, datetime):
        return d_str
    if isinstance(d_str, datetime):
        return d_str.date()
    cleaned = str(d_str).strip()
    if "T" in cleaned and len(cleaned) >= 10:
        cleaned = cleaned[:10]
    # Strip ordinal suffixes (e.g. 1st, 2nd, 3rd, 15th)
    cleaned = re.sub(r"(\d+)(st|nd|rd|th)\b", r"\1", cleaned, flags=re.I)
    cleaned = re.sub(r"\s+", " ", cleaned)
    formats = (
        "%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%m/%d/%Y", "%Y/%m/%d",
        "%d.%m.%Y", "%Y.%m.%d",
        "%d %B %Y", "%d %b %Y", "%d-%B-%Y", "%d-%b-%Y",
        "%B %d, %Y", "%b %d, %Y", "%B %d %Y", "%b %d %Y",
        "%d-%m-%y", "%d/%m/%y",
    )
    for fmt in formats:
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            pass
    return None


def parse_time_to_minutes(t_str: Optional[str]) -> Optional[int]:
    if not t_str:
        return None
    s = str(t_str).strip().upper()
    s = s.replace(".", ":").replace("HRS", "").replace("HR", "").strip()
    # Handle 12-hour format with AM/PM
    m_12 = re.match(r"^(\d{1,2})(?::(\d{2}))?\s*([AP])\.?M\.?$", s)
    if m_12:
        hr = int(m_12.group(1))
        mn = int(m_12.group(2) or 0)
        ampm = m_12.group(3)
        if hr < 1 or hr > 12 or mn < 0 or mn > 59:
            return None
        if ampm == "A":
            hr = 0 if hr == 12 else hr
        else:
            hr = 12 if hr == 12 else hr + 12
        return hr * 60 + mn
    # Handle 24-hour format HH:MM or HH:MM:SS
    m_24 = re.match(r"^(\d{1,2}):(\d{2})(?::\d{2})?$", s)
    if m_24:
        hr = int(m_24.group(1))
        mn = int(m_24.group(2))
        if 0 <= hr <= 23 and 0 <= mn <= 59:
            return hr * 60 + mn
    return None


def times_differ(time_a: str, time_b: str, tolerance_minutes: int = INCIDENT_TIME_TOLERANCE_MINUTES) -> Tuple[bool, Optional[int]]:
    min_a = parse_time_to_minutes(time_a)
    min_b = parse_time_to_minutes(time_b)
    if min_a is None or min_b is None:
        return False, None
    diff = abs(min_a - min_b)
    # Circular wraparound across midnight
    circular_diff = min(diff, 1440 - diff)
    return circular_diff > tolerance_minutes, circular_diff


_LOCATION_STOPWORDS = {
    "near", "opp", "opposite", "beside", "behind", "outside", "inside",
    "at", "in", "on", "of", "the", "and", "to", "from", "by", "area",
    "road", "rd", "street", "st", "marg", "lane", "ln", "ave", "avenue",
    "sector", "phase", "block", "plot", "no", "india", "maharashtra",
}


def normalize_location_tokens(loc: Optional[str]) -> set:
    if not loc:
        return set()
    cleaned = re.sub(r"[^a-zA-Z0-9\s]", " ", str(loc).lower())
    return {w for w in cleaned.split() if len(w) > 2 and w not in _LOCATION_STOPWORDS}


def locations_match(loc_a: str, loc_b: str, threshold: float = LOCATION_MATCH_OVERLAP_THRESHOLD) -> bool:
    ta = normalize_location_tokens(loc_a)
    tb = normalize_location_tokens(loc_b)
    if not ta or not tb:
        return True
    if ta == tb:
        return True
    inter = ta.intersection(tb)
    union = ta.union(tb)
    if not inter:
        return False
    # Exact subset with >= 2 meaningful tokens handles "Western Express Highway, Andheri Flyover, Mumbai" vs "Andheri Flyover, Mumbai"
    if len(inter) >= 2 and (ta.issubset(tb) or tb.issubset(ta)):
        return True
    jaccard = len(inter) / len(union) if union else 1.0
    return jaccard >= threshold


def parse_currency_safely(v: Any) -> Optional[float]:
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip()
    if not s:
        return None
    s = re.sub(r"(?:INR|Rs\.?|₹|\$|€)", "", s, flags=re.I)
    s = re.sub(r"[,\s]", "", s)
    m = re.search(r"-?\d+(?:\.\d+)?", s)
    if not m:
        return None
    try:
        return float(m.group(0))
    except ValueError:
        return None


def parse_bool_safely(v: Any) -> Optional[bool]:
    if v is None:
        return None
    if isinstance(v, bool):
        return v
    s = str(v).strip().lower()
    if s in {"true", "yes", "y", "1"}:
        return True
    if s in {"false", "no", "n", "0", "none", "nil"}:
        return False
    return None


def _base_doc_key(docs_dict: Dict[str, Any]) -> str:
    if "claim_form" in docs_dict:
        return "claim_form"
    return next(iter(docs_dict.keys()))


def check_motor_registration_numbers(extracted_by_doc: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    findings = []
    reg_numbers = {}

    for doc_type, data in extracted_by_doc.items():
        reg = data.get("vehicle_registration")
        if reg:
            norm = normalize_text(reg)
            if norm:
                reg_numbers[doc_type] = {
                    "raw": str(reg).strip(),
                    "normalized": norm,
                    "doc_name": data.get("document_name", doc_type),
                    "page": data.get("page", 1),
                }

    if len(reg_numbers) > 1:
        first_doc = _base_doc_key(reg_numbers)
        first_norm = reg_numbers[first_doc]["normalized"]
        for doc_type, info in reg_numbers.items():
            if doc_type == first_doc:
                continue
            if info["normalized"] != first_norm:
                findings.append({
                    "finding_type": "reg_mismatch",
                    "field": "vehicle_registration",
                    "expected_value": reg_numbers[first_doc]["raw"],
                    "found_value": info["raw"],
                    "source_document": info["doc_name"],
                    "status": "inconsistent",
                    "severity": "high",
                    "explanation": (
                        f"Vehicle registration mismatch between {first_doc} ({reg_numbers[first_doc]['raw']}) "
                        f"and {info['doc_name']} ({info['raw']})."
                    ),
                    "evidence_docs": [
                        {"document": reg_numbers[first_doc]["doc_name"], "page": reg_numbers[first_doc]["page"]},
                        {"document": info["doc_name"], "page": info["page"]},
                    ],
                })
    return findings


def check_policyholder_identity(extracted_by_doc: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Checks policyholder name and policy number consistency across claim & documents."""
    findings = []

    # 1. Policyholder / customer name
    names = {}
    for doc_type, data in extracted_by_doc.items():
        nm = data.get("customer_name")
        if nm and str(nm).strip():
            names[doc_type] = {
                "raw": str(nm).strip(),
                "doc_name": data.get("document_name", doc_type),
                "page": data.get("page", 1),
            }

    if len(names) > 1:
        base_doc = _base_doc_key(names)
        base_raw = names[base_doc]["raw"]
        for doc_type, info in names.items():
            if doc_type == base_doc:
                continue
            if not names_match(base_raw, info["raw"]):
                findings.append({
                    "finding_type": "identity_mismatch",
                    "field": "customer_name",
                    "expected_value": base_raw,
                    "found_value": info["raw"],
                    "source_document": info["doc_name"],
                    "status": "inconsistent",
                    "severity": "high",
                    "explanation": (
                        f"Policyholder name mismatch: submitted/baseline '{base_raw}' differs from "
                        f"'{info['raw']}' extracted from {info['doc_name']}."
                    ),
                    "evidence_docs": [
                        {"document": names[base_doc]["doc_name"], "page": names[base_doc]["page"]},
                        {"document": info["doc_name"], "page": info["page"]},
                    ],
                })

    # 2. Policy number
    pol_nums = {}
    for doc_type, data in extracted_by_doc.items():
        pn = data.get("policy_number")
        if pn and str(pn).strip():
            norm = normalize_text(pn)
            if norm:
                pol_nums[doc_type] = {
                    "raw": str(pn).strip(),
                    "normalized": norm,
                    "doc_name": data.get("document_name", doc_type),
                    "page": data.get("page", 1),
                }

    if len(pol_nums) > 1:
        base_doc = _base_doc_key(pol_nums)
        base_norm = pol_nums[base_doc]["normalized"]
        for doc_type, info in pol_nums.items():
            if doc_type == base_doc:
                continue
            if info["normalized"] != base_norm:
                findings.append({
                    "finding_type": "policy_number_mismatch",
                    "field": "policy_number",
                    "expected_value": pol_nums[base_doc]["raw"],
                    "found_value": info["raw"],
                    "source_document": info["doc_name"],
                    "status": "inconsistent",
                    "severity": "high",
                    "explanation": (
                        f"Policy number mismatch: submitted/baseline '{pol_nums[base_doc]['raw']}' differs from "
                        f"'{info['raw']}' extracted from {info['doc_name']}."
                    ),
                    "evidence_docs": [
                        {"document": pol_nums[base_doc]["doc_name"], "page": pol_nums[base_doc]["page"]},
                        {"document": info["doc_name"], "page": info["page"]},
                    ],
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
                    "raw": str(acc_date_str).strip(),
                    "date": d,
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
                    "field": "accident_date",
                    "expected_value": str(base_date),
                    "found_value": str(info["date"]),
                    "source_document": info["doc_name"],
                    "status": "inconsistent",
                    "severity": "medium",
                    "explanation": (
                        f"Submitted accident date ({base_date}) differs from supporting document "
                        f"{info['doc_name']} ({info['raw']} / {info['date']})."
                    ),
                    "evidence_docs": [
                        {"document": dates_found[base_doc]["doc_name"], "page": dates_found[base_doc]["page"]},
                        {"document": info["doc_name"], "page": info["page"]},
                    ],
                })
    return findings


def check_incident_times(extracted_by_doc: Dict[str, Dict[str, Any]], field_name: str = "accident_time") -> List[Dict[str, Any]]:
    findings = []
    times_found = {}

    for doc_type, data in extracted_by_doc.items():
        t_str = data.get("accident_time") or data.get("incident_time")
        if t_str and parse_time_to_minutes(str(t_str)) is not None:
            times_found[doc_type] = {
                "raw": str(t_str).strip(),
                "doc_name": data.get("document_name", doc_type),
                "page": data.get("page", 1),
            }

    if len(times_found) > 1:
        base_doc = _base_doc_key(times_found)
        base_raw = times_found[base_doc]["raw"]
        for doc_type, info in times_found.items():
            if doc_type == base_doc:
                continue
            is_diff, diff_mins = times_differ(base_raw, info["raw"])
            if is_diff:
                findings.append({
                    "finding_type": "time_mismatch",
                    "field": field_name,
                    "expected_value": base_raw,
                    "found_value": info["raw"],
                    "source_document": info["doc_name"],
                    "status": "inconsistent",
                    "severity": "medium",
                    "explanation": (
                        f"Incident time mismatch: '{base_raw}' ({times_found[base_doc]['doc_name']}) differs from "
                        f"'{info['raw']}' ({info['doc_name']}) by {diff_mins} minutes."
                    ),
                    "evidence_docs": [
                        {"document": times_found[base_doc]["doc_name"], "page": times_found[base_doc]["page"]},
                        {"document": info["doc_name"], "page": info["page"]},
                    ],
                })
    return findings


def check_incident_locations(extracted_by_doc: Dict[str, Dict[str, Any]], field_name: str = "accident_location") -> List[Dict[str, Any]]:
    findings = []
    locs_found = {}

    for doc_type, data in extracted_by_doc.items():
        loc_str = data.get("accident_location") or data.get("incident_location")
        if loc_str and str(loc_str).strip():
            locs_found[doc_type] = {
                "raw": str(loc_str).strip(),
                "doc_name": data.get("document_name", doc_type),
                "page": data.get("page", 1),
            }

    if len(locs_found) > 1:
        base_doc = _base_doc_key(locs_found)
        base_raw = locs_found[base_doc]["raw"]
        for doc_type, info in locs_found.items():
            if doc_type == base_doc:
                continue
            if not locations_match(base_raw, info["raw"]):
                findings.append({
                    "finding_type": "location_mismatch",
                    "field": field_name,
                    "expected_value": base_raw,
                    "found_value": info["raw"],
                    "source_document": info["doc_name"],
                    "status": "inconsistent",
                    "severity": "medium",
                    "explanation": (
                        f"Incident location mismatch: '{base_raw}' ({locs_found[base_doc]['doc_name']}) "
                        f"differs significantly from '{info['raw']}' ({info['doc_name']})."
                    ),
                    "evidence_docs": [
                        {"document": locs_found[base_doc]["doc_name"], "page": locs_found[base_doc]["page"]},
                        {"document": info["doc_name"], "page": info["page"]},
                    ],
                })
    return findings


def check_third_party_involvement(extracted_by_doc: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    findings = []
    tp_found = {}

    for doc_type, data in extracted_by_doc.items():
        if "third_party_involved" in data and data["third_party_involved"] is not None:
            parsed = parse_bool_safely(data["third_party_involved"])
            if parsed is not None:
                tp_found[doc_type] = {
                    "value": parsed,
                    "raw": "Yes" if parsed else "No",
                    "doc_name": data.get("document_name", doc_type),
                    "page": data.get("page", 1),
                }

    if len(tp_found) > 1:
        base_doc = _base_doc_key(tp_found)
        base_val = tp_found[base_doc]["value"]
        for doc_type, info in tp_found.items():
            if doc_type == base_doc:
                continue
            if info["value"] != base_val:
                findings.append({
                    "finding_type": "third_party_mismatch",
                    "field": "third_party_involved",
                    "expected_value": tp_found[base_doc]["raw"],
                    "found_value": info["raw"],
                    "source_document": info["doc_name"],
                    "status": "inconsistent",
                    "severity": "medium",
                    "explanation": (
                        f"Third-party involvement mismatch: {tp_found[base_doc]['doc_name']} indicates "
                        f"'{tp_found[base_doc]['raw']}', while {info['doc_name']} indicates '{info['raw']}'."
                    ),
                    "evidence_docs": [
                        {"document": tp_found[base_doc]["doc_name"], "page": tp_found[base_doc]["page"]},
                        {"document": info["doc_name"], "page": info["page"]},
                    ],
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
                        f"- Finding: Repair invoice exceeds baseline as invoice submitted without a valid baseline repair estimate.\n"
                        f"- Suggested Action: Request an itemized invoice and supporting repair evidence for verification."
                    ),
                    "evidence_docs": [
                        {"document": est_data.get("document_name", "repair_estimate.pdf"), "page": est_data.get("page", 1), "excerpt": f"Estimated Cost: ₹{e:,.2f}"},
                        {"document": inv_data.get("document_name", "repair_invoice.pdf"), "page": inv_data.get("page", 1), "excerpt": f"Actual Invoice: ₹{i:,.2f}"},
                    ],
                })
            return findings

        percentage_difference = (difference / e) * 100.0

        # Motor Threshold: Flag if invoice is significantly higher than estimate (> 25% increase and > ₹5,000 difference)
        if i > e * 1.25 and difference > 5000:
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
