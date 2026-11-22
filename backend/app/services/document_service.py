import re
import json
from typing import Dict, List, Any, Optional, Tuple
from app.utils.logger import logger
from app.core.config import settings

class DocumentService:
    @staticmethod
    def classify_document(filename: str, page_texts: List[Dict[str, Any]], category: str) -> str:
        """
        Classifies document based on text content and filename.
        Returns document_type: policy, claim_form, rc, fir, repair_estimate, repair_invoice, ownership_proof, incident_report, photo, or other.
        """
        lower_fn = filename.lower()
        ext = lower_fn.split(".")[-1] if "." in lower_fn else ""
        if ext in ["jpg", "jpeg", "png", "bmp", "tiff"]:
            return "photo"

        # Check filename first if it explicitly contains clear document role indicators
        if "estimate" in lower_fn or "quote" in lower_fn:
            return "repair_estimate"
        if "invoice" in lower_fn or "bill" in lower_fn:
            return "repair_invoice"
        if "rc" in lower_fn or "registration" in lower_fn:
            return "rc"
        if ("incident" in lower_fn or "intimation" in lower_fn) and "fir" not in lower_fn and "police" not in lower_fn:
            return "incident_report"
        if "policy" in lower_fn or "schedule" in lower_fn:
            return "policy"
        if "claim" in lower_fn or "form" in lower_fn:
            return "claim_form"
        if "fir" in lower_fn or "police" in lower_fn:
            return "fir"
        if "deed" in lower_fn or "ownership" in lower_fn or "tax" in lower_fn:
            return "ownership_proof"
        if "survey" in lower_fn or "fire" in lower_fn:
            return "incident_report"

        full_text = " ".join([p.get("text", "") for p in page_texts]).lower()

        # Check by content patterns (safeguarding against negation phrases like "not a police report", "not an fir", "not a final bill")
        if ("first information report" in full_text or "fir no" in full_text or "police station" in full_text) and "not a police" not in full_text and "not an fir" not in full_text:
            return "fir"
        if "registration certificate" in full_text or "form 23" in full_text or "chassis no" in full_text:
            return "rc"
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

        # 1. Customer Name
        name_match = re.search(r"(?:Name(?:\s+of\s+Insured|\s+of\s+Policyholder|\s+of\s+Customer)?|Customer Name|Insured Name)[:\s]+([A-Za-z \t\.]{3,30})", full_text, re.I)
        if name_match:
            data["customer_name"] = name_match.group(1).strip()

        # 2. Policy Number
        pol_match = re.search(r"(?:Policy\s*(?:No|Number|#)?[:\s]+)([A-Z0-9\-\/]{6,25})", full_text, re.I)
        if pol_match:
            data["policy_number"] = pol_match.group(1).strip()

        # 3. Vehicle Registration (e.g. MH28AB1234, DL-01-AB-1234, etc.)
        reg_match = re.search(r"(?:Reg(?:istration)?\s*(?:No|Number)?[:\s]+)?([A-Z]{2}[-\s]?[0-9]{1,2}[-\s]?[A-Z]{1,3}[-\s]?[0-9]{4})", full_text, re.I)
        if reg_match:
            data["vehicle_registration"] = re.sub(r"[-\s]", "", reg_match.group(1).upper())

        # 4. Dates
        # Incident / Accident Date (supports numeric dates or alphanumeric month names like 15 November 2026)
        date_match = re.search(
            r"(?:Date\s+of\s+(?:Accident|Loss|Incident)|Accident\s+Date|Incident\s+Date(?:\s+recorded(?:\s+in\s+this\s+document)?)?)[:\s\n]+(\d{1,2}(?:st|nd|rd|th)?[\s\-\/\.](?:[A-Za-z]+|\d{1,2})[\s\-\/\.]\d{2,4}|\d{4}[\-\/\.]\d{1,2}[\-\/\.]\d{1,2})",
            full_text,
            re.I
        )
        if date_match:
            data["incident_date"] = date_match.group(1).strip()
            data["accident_date"] = date_match.group(1).strip()

        # 5. Amounts & Repair Cost Extraction
        def normalize_currency_amount(val_str: Any) -> Optional[float]:
            if val_str is None:
                return None
            if isinstance(val_str, (int, float)):
                return float(val_str)
            s = str(val_str).strip()
            # Remove currency symbols (₹, INR, Rs., Rs, $, EUR) and commas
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
                r"(?:Estimated\s+(?:Repair\s+)?(?:Amount|Cost|Total)|Repair\s+Estimate|Estimate\s+Amount|Preliminary\s+Estimate|Total\s+(?:Estimated\s+)?(?:Amount|Cost|Bill|Estimate)|Gross\s+Total|Total)[:\s\n]+(?:INR|Rs\.?|₹|\$)?\s*([0-9,]+(?:\.[0-9]{1,2})?)",
                full_text,
                re.I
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
                r"(?:Actual\s+(?:Repair\s+)?Invoice|Final\s+(?:Repair\s+)?Invoice|Repair\s+Invoice|Invoice\s+(?:Amount|Total)|Total\s+(?:Invoice\s+)?(?:Amount|Cost|Bill)|Final\s+Bill|Gross\s+Total|Net\s+Amount|Billed\s+Amount|Grand\s+Total|Total)[:\s\n]+(?:INR|Rs\.?|₹|\$)?\s*([0-9,]+(?:\.[0-9]{1,2})?)",
                full_text,
                re.I
            )
            if inv_pattern:
                val = normalize_currency_amount(inv_pattern.group(1))
                if val is not None:
                    data["invoice_amount"] = val
                    data["repair_amount"] = val

        # Generic fallback for amounts
        if "repair_estimate" not in data and "invoice_amount" not in data:
            amt_match = re.search(
                r"(?:Total\s+(?:Amount|Estimate|Invoice|Cost|Bill)|Invoice\s+Amount|Estimated\s+(?:Cost|Amount)|Gross\s+Total|Final\s+Amount)[:\s\n]+(?:INR|Rs\.?|₹|\$)?\s*([0-9,]+(?:\.[0-9]{1,2})?)",
                full_text,
                re.I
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

        # 6. Invoice Number (require No / Number / # or avoid stopwords like 'for', 'detection')
        inv_stopwords = {"for", "and", "the", "not", "copy", "details", "date", "amount", "total", "table", "item", "itemization", "field", "value", "detection"}
        for inv_m in re.finditer(r"(?:Invoice\s*(?:No|Number|#|Ref)?[:\s\n]+)([A-Z0-9\-\/]{3,25})", full_text, re.I):
            candidate = inv_m.group(1).strip()
            if candidate.lower() not in inv_stopwords and any(c.isdigit() for c in candidate):
                data["invoice_number"] = candidate
                break

        # 7. Property Address
        addr_match = re.search(r"(?:Property\s+Address|Premises\s+Address|Location\s+of\s+Loss|Site\s+Address)[:\s]+([^,\n]+(?:,[^,\n]+){1,4})", full_text, re.I)
        if addr_match:
            data["property_address"] = addr_match.group(1).strip()

        # 8. Policy Validity Dates
        # Check range pattern: Policy Period: X to Y
        val_match = re.search(
            r"(?:Policy\s+Period|Period\s+of\s+Insurance|Validity)[:\s\n]+(?:From\s+)?(\d{1,2}(?:st|nd|rd|th)?[\s\-\/\.](?:[A-Za-z]+|\d{1,2})[\s\-\/\.]\d{2,4}|\d{4}[\-\/\.]\d{1,2}[\-\/\.]\d{1,2})\s+(?:to|TO|-)\s+(\d{1,2}(?:st|nd|rd|th)?[\s\-\/\.](?:[A-Za-z]+|\d{1,2})[\s\-\/\.]\d{2,4}|\d{4}[\-\/\.]\d{1,2}[\-\/\.]\d{1,2})",
            full_text,
            re.I
        )
        if val_match:
            data["policy_start_date"] = val_match.group(1).strip()
            data["policy_expiry_date"] = val_match.group(2).strip()
        else:
            # Check separate start & expiry labels
            start_m = re.search(
                r"(?:Own\s+Damage\s+cover\s+start|Cover\s+start|Policy\s+start|Valid\s+From|Policy\s+issue\s+date|Period\s+From)[:\s\n]+(\d{1,2}(?:st|nd|rd|th)?[\s\-\/\.](?:[A-Za-z]+|\d{1,2})[\s\-\/\.]\d{2,4}|\d{4}[\-\/\.]\d{1,2}[\-\/\.]\d{1,2})",
                full_text,
                re.I
            )
            end_m = re.search(
                r"(?:Own\s+Damage\s+cover\s+expiry|Third-party\s+cover\s+expiry|Cover\s+expiry|Policy\s+expiry|Valid\s+(?:To|Upto|Until)|Expiry\s+Date|Period\s+To)[:\s\n]+(\d{1,2}(?:st|nd|rd|th)?[\s\-\/\.](?:[A-Za-z]+|\d{1,2})[\s\-\/\.]\d{2,4}|\d{4}[\-\/\.]\d{1,2}[\-\/\.]\d{1,2})",
                full_text,
                re.I
            )
            if start_m:
                data["policy_start_date"] = start_m.group(1).strip()
            if end_m:
                data["policy_expiry_date"] = end_m.group(1).strip()

        # 9. Deductible & Coverage Limit
        ded_match = re.search(r"(?:Deductible|Excess)[:\s]+(?:INR|Rs\.?|₹|\$)?\s*([0-9,]+)", full_text, re.I)
        if ded_match:
            try:
                data["deductible"] = float(ded_match.group(1).replace(",", ""))
            except ValueError:
                pass

        lim_match = re.search(r"(?:Sum\s+Insured|Coverage\s+Limit|IDV|Insured\s+Declared\s+Value)[:\s]+(?:INR|Rs\.?|₹|\$)?\s*([0-9,]+)", full_text, re.I)
        if lim_match:
            try:
                data["coverage_limit"] = float(lim_match.group(1).replace(",", ""))
            except ValueError:
                pass

        return {
            "fields": data,
            "confidence": confidence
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
Extract structured fields from the following insurance document text of type '{doc_type}' for '{category}' insurance.
Return ONLY valid JSON matching this exact structure:
{{
  "customer_name": "string or null",
  "policy_number": "string or null",
  "vehicle_registration": "string or null",
  "vehicle_model": "string or null",
  "property_address": "string or null",
  "incident_date": "YYYY-MM-DD or null",
  "repair_estimate": number or null,
  "invoice_amount": number or null,
  "invoice_number": "string or null",
  "policy_start_date": "YYYY-MM-DD or null",
  "policy_expiry_date": "YYYY-MM-DD or null",
  "coverage_limit": number or null,
  "deductible": number or null,
  "incident_description": "string or null",
  "confidence": number between 0.8 and 1.0
}}

Document text:
\"\"\"
{full_text[:4000]}
\"\"\"
"""
            response = model.generate_content(prompt)
            text_resp = response.text.strip()
            # Clean possible markdown fence
            if text_resp.startswith("```json"):
                text_resp = text_resp[7:]
            if text_resp.startswith("```"):
                text_resp = text_resp[3:]
            if text_resp.endswith("```"):
                text_resp = text_resp[:-3]
            data = json.loads(text_resp.strip())
            return {
                "fields": {k: v for k, v in data.items() if k != "confidence" and v is not None},
                "confidence": data.get("confidence", 0.95)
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
