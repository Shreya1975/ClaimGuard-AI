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

        full_text = " ".join([p.get("text", "") for p in page_texts]).lower()

        # Check by content patterns first
        if "first information report" in full_text or "fir no" in full_text or "police station" in full_text:
            return "fir"
        if "registration certificate" in full_text or "form 23" in full_text or "chassis no" in full_text:
            return "rc"
        if "tax invoice" in full_text or "final bill" in full_text or "invoice no" in full_text or "invoice amount" in full_text:
            return "repair_invoice"
        if "estimate" in full_text or "quotation" in full_text or "preliminary estimate" in full_text or "labor estimate" in full_text:
            return "repair_estimate"
        if "policy schedule" in full_text or "period of insurance" in full_text or "policy number" in full_text and "terms and conditions" in full_text:
            return "policy"
        if "claim form" in full_text or "claim application" in full_text or "driver details" in full_text or "claimant declaration" in full_text:
            return "claim_form"
        if "title deed" in full_text or "ownership proof" in full_text or "property tax receipt" in full_text or "lease agreement" in full_text:
            return "ownership_proof"
        if "surveyor report" in full_text or "incident report" in full_text or "fire department report" in full_text:
            return "incident_report"

        # Fallback to filename keywords
        if "rc" in lower_fn or "registration" in lower_fn:
            return "rc"
        if "fir" in lower_fn or "police" in lower_fn:
            return "fir"
        if "invoice" in lower_fn or "bill" in lower_fn:
            return "repair_invoice"
        if "estimate" in lower_fn or "quote" in lower_fn:
            return "repair_estimate"
        if "policy" in lower_fn:
            return "policy"
        if "claim" in lower_fn or "form" in lower_fn:
            return "claim_form"
        if "deed" in lower_fn or "ownership" in lower_fn or "tax" in lower_fn:
            return "ownership_proof"
        if "incident" in lower_fn or "survey" in lower_fn or "fire" in lower_fn:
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
        # Incident / Accident Date
        date_match = re.search(r"(?:Date\s+of\s+(?:Accident|Loss|Incident)|Accident\s+Date|Incident\s+Date)[:\s]+(\d{1,2}[-\/\.]\d{1,2}[-\/\.]\d{2,4}|\d{4}[-\/\.]\d{1,2}[-\/\.]\d{1,2})", full_text, re.I)
        if date_match:
            data["incident_date"] = date_match.group(1).strip()
            data["accident_date"] = date_match.group(1).strip()

        # 5. Amounts
        amt_match = re.search(r"(?:Total\s+(?:Amount|Estimate|Invoice|Cost|Bill)|Invoice\s+Amount|Estimated\s+Cost|Gross\s+Total)[:\s]+(?:INR|Rs\.?|₹|\$)?\s*([0-9,]+(?:\.[0-9]{2})?)", full_text, re.I)
        if amt_match:
            amt_str = amt_match.group(1).replace(",", "")
            try:
                amt_val = float(amt_str)
                if doc_type == "repair_estimate":
                    data["repair_estimate"] = amt_val
                    data["estimate_amount"] = amt_val
                elif doc_type == "repair_invoice":
                    data["invoice_amount"] = amt_val
                    data["repair_amount"] = amt_val
            except ValueError:
                pass

        # 6. Invoice Number (require No / Number / # or avoid Amount)
        inv_match = re.search(r"(?:Invoice\s*(?:No|Number|#)[:\s]+)([A-Z0-9\-\/]{3,20})", full_text, re.I)
        if inv_match:
            data["invoice_number"] = inv_match.group(1).strip()

        # 7. Property Address
        addr_match = re.search(r"(?:Property\s+Address|Premises\s+Address|Location\s+of\s+Loss|Site\s+Address)[:\s]+([^,\n]+(?:,[^,\n]+){1,4})", full_text, re.I)
        if addr_match:
            data["property_address"] = addr_match.group(1).strip()

        # 8. Policy Validity Dates
        val_match = re.search(r"(?:Policy\s+Period|Period\s+of\s+Insurance|Validity)[:\s]+(?:From\s+)?(\d{1,2}[-\/\.]\d{1,2}[-\/\.]\d{2,4})\s+(?:to|TO|-)\s+(\d{1,2}[-\/\.]\d{1,2}[-\/\.]\d{2,4})", full_text, re.I)
        if val_match:
            data["policy_start_date"] = val_match.group(1).strip()
            data["policy_expiry_date"] = val_match.group(2).strip()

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
