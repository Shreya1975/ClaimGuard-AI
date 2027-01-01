import re
import json
from typing import Dict, List, Any, Optional
from app.utils.logger import logger
from app.core.config import settings


class DocumentService:
    @staticmethod
    def classify_document(filename: str, page_texts: List[Dict[str, Any]], category: str) -> str:
        """
        Classifies document based on text content and filename.
        Returns canonical document_type: policy, claim_form, rc, driving_license, fir,
        repair_estimate, repair_invoice, ownership_proof, incident_report, photo, or other.
        """
        lower_fn = filename.lower()
        ext = lower_fn.split(".")[-1] if "." in lower_fn else ""
        if ext in ["jpg", "jpeg", "png", "bmp", "tiff"]:
            return "photo"

        # Check filename first if it explicitly contains clear document role indicators
        if "estimate" in lower_fn or "quote" in lower_fn or "assessment" in lower_fn:
            return "repair_estimate"
        if "invoice" in lower_fn or "bill" in lower_fn:
            return "repair_invoice"
        if "photo" in lower_fn or "image" in lower_fn:
            return "photo"
        if "license" in lower_fn or "licence" in lower_fn or re.search(r"\bdl\b", lower_fn):
            return "driving_license"
        if re.search(r"\brc\b", lower_fn) or "rc_book" in lower_fn or "rc_sample" in lower_fn or "registration" in lower_fn:
            return "rc"
        if ("incident" in lower_fn or "intimation" in lower_fn) and "fir" not in lower_fn and "police" not in lower_fn:
            return "incident_report"
        if "policy" in lower_fn or "schedule" in lower_fn:
            return "policy"
        if "claim" in lower_fn or "form" in lower_fn or "fnol" in lower_fn:
            return "claim_form"
        if "fir" in lower_fn or "police" in lower_fn:
            return "fir"
        if "deed" in lower_fn or "ownership" in lower_fn or "tax" in lower_fn:
            return "ownership_proof"
        if "survey" in lower_fn or "fire" in lower_fn:
            return "incident_report"

        full_text = " ".join([p.get("text", "") for p in page_texts]).lower()

        # Check by content patterns (safeguarding against negation phrases)
        if ("first information report" in full_text or "fir no" in full_text or "police station" in full_text) and "not a police" not in full_text and "not an fir" not in full_text:
            return "fir"
        if "registration certificate" in full_text or "form 23" in full_text or "chassis no" in full_text:
            return "rc"
        if "driving licence" in full_text or "driving license" in full_text or "driver licence" in full_text or "driver license" in full_text:
            return "driving_license"
        if ("estimate" in full_text or "quotation" in full_text or "preliminary estimate" in full_text or "labor estimate" in full_text) and "final invoice" not in full_text:
            return "repair_estimate"
        if ("tax invoice" in full_text or "final bill" in full_text or "invoice no" in full_text or "invoice amount" in full_text) and "not a final bill" not in full_text:
            return "repair_invoice"
        if "policy schedule" in full_text or "period of insurance" in full_text or ("policy number" in full_text and "terms and conditions" in full_text):
            return "policy"
        if "claim form" in full_text or "claim application" in full_text or "driver details" in full_text or "claimant declaration" in full_text:
            return "claim_form"
        if "title deed" in full_text or "ownership proof" in full_text or "property tax receipt" in full_text or "lease agreement" in full_text:
            return "ownership_proof"
        if "surveyor report" in full_text or "incident report" in full_text or "fire department report" in full_text or "incident intimation" in full_text:
            return "incident_report"

        return "other"

    @staticmethod
    def extract_structured_fields_regex(doc_type: str, full_text: str, category: str) -> Dict[str, Any]:
        """Deterministic regex-based field extractor (reliable fallback and instant parser)."""
        data: Dict[str, Any] = {}
        confidence = 0.92

        # 1. Policyholder / Customer Name (stop at newline to avoid capturing next label)
        name_match = re.search(
            r"(?:Name(?:\s+of\s+(?:Insured|Policyholder|Customer))?|Customer(?:\s+Name)?|Insured(?:\s+Name)?|Policyholder(?:\s+Name)?|Owner(?:\s+Name)?|Driver(?:\s+Name)?)[: \t]+([A-Za-z][A-Za-z \t\.]{1,40}?)(?:\r?\n|$)",
            full_text,
            re.I,
        )
        if name_match:
            candidate = re.sub(r"\s+", " ", name_match.group(1)).strip(" .:-")
            # Avoid bogus label captures
            if candidate and candidate.lower() not in {"details", "signature", "address", "number", "no", "id"}:
                data["customer_name"] = candidate

        # 2. Policy Number
        pol_match = re.search(
            r"(?:Policy\s*(?:No|Number|#)?[: \t]+)([A-Z0-9\-\/]{6,25})",
            full_text,
            re.I,
        )
        if pol_match:
            candidate = pol_match.group(1).strip()
            if any(c.isdigit() for c in candidate):
                data["policy_number"] = candidate

        # 3. Vehicle Registration (e.g. MH28AB1234, DL-01-AB-1234)
        reg_match = re.search(
            r"(?:Reg(?:istration)?\s*(?:No|Number)?[: \t]+|Vehicle[: \t]+)?\b([A-Z]{2}[-\s]?[0-9]{1,2}[-\s]?[A-Z]{1,3}[-\s]?[0-9]{4})\b",
            full_text,
            re.I,
        )
        if reg_match:
            data["vehicle_registration"] = re.sub(r"[-\s]", "", reg_match.group(1).upper())

        # 4. Incident / Accident Date (supports numeric and month-name formats)
        date_match = re.search(
            r"(?:Date\s+of\s+(?:Accident|Loss|Incident)|Accident\s+Date|Incident\s+Date(?:\s+recorded(?:\s+in\s+this\s+document)?)?|Loss\s+Date)[: \t\n]+(\d{1,2}(?:st|nd|rd|th)?[\s\-\/\.](?:[A-Za-z]+|\d{1,2})[\s\-\/\.]\d{2,4}|\d{4}[\-\/\.]\d{1,2}[\-\/\.]\d{1,2}|[A-Za-z]+\s+\d{1,2}(?:st|nd|rd|th)?,?\s+\d{4})",
            full_text,
            re.I,
        )
        if date_match:
            val = date_match.group(1).strip()
            data["incident_date"] = val
            data["accident_date"] = val

        # 4b. Incident / Accident Time (e.g. 14:30, 23:45, 2:30 PM, 14.30)
        time_match = re.search(
            r"(?:Time\s+of\s+(?:Accident|Loss|Incident)|Accident\s+Time|Incident\s+Time)[: \t]+(\d{1,2}[:\.]\d{2}(?:\s*[APap]\.?[Mm]\.?)?|\d{1,2}\s*[APap]\.?[Mm]\.?)",
            full_text,
            re.I,
        )
        if time_match:
            t_val = time_match.group(1).strip()
            data["incident_time"] = t_val
            data["accident_time"] = t_val

        # 4c. Incident / Accident Location
        loc_match = re.search(
            r"(?:Incident\s+Location|Accident\s+Location|Location\s+of\s+(?:Accident|Incident|Loss)|Place\s+of\s+(?:Accident|Incident|Occurrence)|Site\s+of\s+(?:Incident|Loss)|Location)[: \t]+([^\r\n]{4,120})",
            full_text,
            re.I,
        )
        if loc_match:
            loc_val = loc_match.group(1).strip(" .")
            if loc_val and loc_val.lower() not in {"n/a", "na", "none", "unknown"}:
                data["incident_location"] = loc_val
                data["accident_location"] = loc_val

        # 4d. Third-Party Involvement (ONLY when explicitly stated; never fabricate)
        tp_no = re.search(
            r"(?:\bno\s+third[\s\-]?party\b|third[\s\-]?party\s+(?:involved|involvement)[: \t]+(?:no|none|false|nil|n/?a))",
            full_text,
            re.I,
        )
        tp_yes = re.search(
            r"(?:third[\s\-]?party\s+(?:involved|involvement)[: \t]+(?:yes|true)|third[\s\-]?party\s+(?:vehicle|driver|claim|pedestrian|property|injury)\s+(?:involved|damaged|hit|struck))",
            full_text,
            re.I,
        )
        if tp_no:
            data["third_party_involved"] = False
        elif tp_yes:
            data["third_party_involved"] = True

        # 4e. Damage Description (explicitly labeled)
        dmg_match = re.search(
            r"(?:Damage\s+Description|Nature\s+of\s+Damage|Description\s+of\s+Damage)[: \t]+([^\r\n]{5,200})",
            full_text,
            re.I,
        )
        if dmg_match:
            data["damage_description"] = dmg_match.group(1).strip()

        # 5. Amounts & Repair Cost Extraction
        def normalize_currency_amount(val_str: Any) -> Optional[float]:
            if val_str is None:
                return None
            if isinstance(val_str, (int, float)):
                return float(val_str)
            s = str(val_str).strip()
            cleaned = re.sub(r"^(?:INR|Rs\.?|₹|\$|EUR)\s*", "", s, flags=re.I)
            cleaned = re.sub(r"[,\s]", "", cleaned)
            m = re.search(r"\d+(?:\.\d+)?", cleaned)
            if m:
                try:
                    return float(m.group(0))
                except ValueError:
                    return None
            return None

        # Targeted extraction for Repair Estimate
        if doc_type in ["repair_estimate", "claim_form", "incident_report", "other"]:
            est_pattern = re.search(
                r"(?:Total\s+Estimated\s+(?:Repair\s+)?(?:Amount|Cost|Bill|Estimate)|Estimated\s+(?:Repair\s+)?(?:Amount|Cost|Total)|Repair\s+Estimate|Estimate\s+Amount|Preliminary\s+Estimate|Total\s+(?:Amount|Cost|Bill|Estimate)|Gross\s+Total|Total)[: \t\n]+(?:INR|Rs\.?|₹|\$)?\s*([0-9,]+(?:\.[0-9]{1,2})?)",
                full_text,
                re.I,
            )
            if est_pattern:
                val = normalize_currency_amount(est_pattern.group(1))
                if val is not None:
                    data["repair_estimate"] = val
                    data["estimate_amount"] = val
                    data["estimated_damage_amount"] = val

        # Targeted extraction for Repair Invoice
        if doc_type in ["repair_invoice", "claim_form", "incident_report", "other"]:
            inv_pattern = re.search(
                r"(?:Total\s+Repair\s+Invoice|Actual\s+(?:Repair\s+)?Invoice|Final\s+(?:Repair\s+)?Invoice|Repair\s+Invoice|Invoice\s+(?:Amount|Total)|Total\s+(?:Invoice\s+)?(?:Amount|Cost|Bill)|Final\s+Bill|Gross\s+Total|Net\s+Amount|Billed\s+Amount|Grand\s+Total|Total)[: \t\n]+(?:INR|Rs\.?|₹|\$)?\s*([0-9,]+(?:\.[0-9]{1,2})?)",
                full_text,
                re.I,
            )
            if inv_pattern:
                val = normalize_currency_amount(inv_pattern.group(1))
                if val is not None:
                    data["invoice_amount"] = val
                    data["repair_amount"] = val

        # Generic fallback for amounts
        if "repair_estimate" not in data and "invoice_amount" not in data:
            amt_match = re.search(
                r"(?:Total\s+(?:Amount|Estimate|Invoice|Cost|Bill)|Invoice\s+Amount|Estimated\s+(?:Cost|Amount)|Gross\s+Total|Final\s+Amount)[: \t\n]+(?:INR|Rs\.?|₹|\$)?\s*([0-9,]+(?:\.[0-9]{1,2})?)",
                full_text,
                re.I,
            )
            if amt_match:
                val = normalize_currency_amount(amt_match.group(1))
                if val is not None:
                    if doc_type == "repair_estimate":
                        data["repair_estimate"] = val
                        data["estimate_amount"] = val
                        data["estimated_damage_amount"] = val
                    elif doc_type == "repair_invoice":
                        data["invoice_amount"] = val
                        data["repair_amount"] = val

        # 6. Invoice Number (require digit and avoid stopwords)
        inv_stopwords = {
            "for", "and", "the", "not", "copy", "details", "date", "amount",
            "total", "table", "item", "itemization", "field", "value", "detection", "test",
        }
        for inv_m in re.finditer(r"(?:Invoice\s*(?:No|Number|#|Ref)?[: \t\n]+)([A-Z0-9\-\/]{3,25})", full_text, re.I):
            candidate = inv_m.group(1).strip()
            if candidate.lower() not in inv_stopwords and any(c.isdigit() for c in candidate):
                data["invoice_number"] = candidate
                break

        # 7. Property Address
        addr_match = re.search(
            r"(?:Property\s+Address|Premises\s+Address|Insured\s+Property(?:\s+Address)?|Location\s+of\s+Loss|Site\s+Address)[: \t]+([^\r\n]{6,150})",
            full_text,
            re.I,
        )
        if addr_match:
            data["property_address"] = addr_match.group(1).strip(" .")

        # 8. Policy Validity Dates
        val_match = re.search(
            r"(?:Policy\s+Period|Period\s+of\s+Insurance|Coverage\s+Period|Validity)[: \t\n]+(?:From\s+)?(\d{1,2}(?:st|nd|rd|th)?[\s\-\/\.](?:[A-Za-z]+|\d{1,2})[\s\-\/\.]\d{2,4}|\d{4}[\-\/\.]\d{1,2}[\-\/\.]\d{1,2})\s+(?:to|TO|-)\s+(\d{1,2}(?:st|nd|rd|th)?[\s\-\/\.](?:[A-Za-z]+|\d{1,2})[\s\-\/\.]\d{2,4}|\d{4}[\-\/\.]\d{1,2}[\-\/\.]\d{1,2})",
            full_text,
            re.I,
        )
        if val_match:
            data["policy_start_date"] = val_match.group(1).strip()
            data["policy_expiry_date"] = val_match.group(2).strip()
        else:
            start_m = re.search(
                r"(?:Own\s+Damage\s+cover\s+start|Cover\s+start|Policy\s+start|Valid\s+From|Policy\s+issue\s+date|Period\s+From)[: \t\n]+(\d{1,2}(?:st|nd|rd|th)?[\s\-\/\.](?:[A-Za-z]+|\d{1,2})[\s\-\/\.]\d{2,4}|\d{4}[\-\/\.]\d{1,2}[\-\/\.]\d{1,2})",
                full_text,
                re.I,
            )
            end_m = re.search(
                r"(?:Own\s+Damage\s+cover\s+expiry|Third-party\s+cover\s+expiry|Cover\s+expiry|Policy\s+expiry|Valid\s+(?:To|Upto|Until)|Expiry\s+Date|Period\s+To)[: \t\n]+(\d{1,2}(?:st|nd|rd|th)?[\s\-\/\.](?:[A-Za-z]+|\d{1,2})[\s\-\/\.]\d{2,4}|\d{4}[\-\/\.]\d{1,2}[\-\/\.]\d{1,2})",
                full_text,
                re.I,
            )
            if start_m:
                data["policy_start_date"] = start_m.group(1).strip()
            if end_m:
                data["policy_expiry_date"] = end_m.group(1).strip()

        # 9. Deductible & Coverage Limit
        ded_match = re.search(r"(?:Deductible|Excess)[: \t]+(?:INR|Rs\.?|₹|\$)?\s*([0-9,]+)", full_text, re.I)
        if ded_match:
            try:
                data["deductible"] = float(ded_match.group(1).replace(",", ""))
            except ValueError:
                pass

        lim_match = re.search(r"(?:Sum\s+Insured|Coverage\s+Limit|IDV|Insured\s+Declared\s+Value)[: \t]+(?:INR|Rs\.?|₹|\$)?\s*([0-9,]+)", full_text, re.I)
        if lim_match:
            try:
                data["coverage_limit"] = float(lim_match.group(1).replace(",", ""))
            except ValueError:
                pass

        return {
            "fields": data,
            "confidence": confidence,
        }

    @staticmethod
    def extract_with_gemini(doc_type: str, full_text: str, category: str) -> Optional[Dict[str, Any]]:
        """Uses Gemini API to extract structured fields into strict JSON if API key is present."""
        if not settings.GEMINI_API_KEY:
            return None
        try:
            import google.generativeai as genai
            genai.configure(api_key=settings.GEMINI_API_KEY)
            model = genai.GenerativeModel("gemini-1.5-flash")

            prompt = f"""You are an expert insurance document extraction system.
Extract ONLY facts explicitly stated in the following insurance document text of type '{doc_type}' for '{category}' insurance.
Never guess or fabricate missing fields; return null when a field is not stated in the document.
Return ONLY valid JSON matching this exact structure:
{{
  "customer_name": "string or null",
  "policy_number": "string or null",
  "vehicle_registration": "string or null",
  "vehicle_model": "string or null",
  "property_address": "string or null",
  "incident_date": "YYYY-MM-DD or null",
  "incident_time": "HH:MM (24-hour) or null",
  "incident_location": "string or null",
  "third_party_involved": true or false or null,
  "damage_description": "string or null",
  "repair_estimate": number or null,
  "invoice_amount": number or null,
  "invoice_number": "string or null",
  "policy_start_date": "YYYY-MM-DD or null",
  "policy_expiry_date": "YYYY-MM-DD or null",
  "coverage_limit": number or null,
  "deductible": number or null,
  "confidence": number between 0.8 and 1.0
}}

Document text:
\"\"\"
{full_text[:4000]}
\"\"\"
"""
            response = model.generate_content(prompt)
            text_resp = response.text.strip()
            if text_resp.startswith("```json"):
                text_resp = text_resp[7:]
            if text_resp.startswith("```"):
                text_resp = text_resp[3:]
            if text_resp.endswith("```"):
                text_resp = text_resp[:-3]
            data = json.loads(text_resp.strip())
            fields = {k: v for k, v in data.items() if k != "confidence" and v is not None}
            # Mirror date/time/location aliases for downstream compatibility
            if "incident_date" in fields and "accident_date" not in fields:
                fields["accident_date"] = fields["incident_date"]
            if "incident_time" in fields and "accident_time" not in fields:
                fields["accident_time"] = fields["incident_time"]
            if "incident_location" in fields and "accident_location" not in fields:
                fields["accident_location"] = fields["incident_location"]
            return {
                "fields": fields,
                "confidence": data.get("confidence", 0.95),
            }
        except Exception as e:
            logger.warning(f"Gemini extraction encountered an issue: {e}. Falling back to deterministic extractor.")
            return None

    @classmethod
    def extract_fields(cls, doc_type: str, full_text: str, category: str) -> Dict[str, Any]:
        """Main extraction pipeline: tries Gemini LLM first if configured, otherwise regex-based deterministic engine."""
        llm_result = cls.extract_with_gemini(doc_type, full_text, category)
        if llm_result:
            return llm_result
        return cls.extract_structured_fields_regex(doc_type, full_text, category)
