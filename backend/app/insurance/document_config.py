from typing import Dict, List, Set, Optional

# Canonical document type identifiers used internally across backend services.
MOTOR_REQUIRED_DOCUMENTS: List[str] = [
    "policy",
    "claim_form",
    "rc",
    "fir",
    "repair_estimate",
    "repair_invoice",
    "photo",
]

PROPERTY_REQUIRED_DOCUMENTS: List[str] = [
    "policy",
    "claim_form",
    "ownership_proof",
    "incident_report",
    "repair_estimate",
    "repair_invoice",
    "photo",
]

OPTIONAL_DOCUMENTS: Set[str] = {
    "driving_license",
    "other",
}

DOCUMENT_TYPE_LABELS: Dict[str, str] = {
    "policy": "Insurance Policy Document",
    "claim_form": "Claim Application Form / Digital FNOL",
    "rc": "Vehicle Registration Certificate (RC)",
    "driving_license": "Driver's License",
    "fir": "Police FIR / Accident Report",
    "repair_estimate": "Initial Repair Estimate / Damage Assessment",
    "repair_invoice": "Final Repair Invoice",
    "ownership_proof": "Property Ownership / Lease Deed",
    "incident_report": "Incident / Fire / Surveyor Report",
    "photo": "Incident / Damage Photograph",
    "other": "Other Supporting Document",
}

# Centralized alias normalization mapping across frontend, backend, and DB records.
DOCUMENT_TYPE_ALIASES: Dict[str, str] = {
    # Policy
    "policy": "policy",
    "policy_document": "policy",
    "policy_schedule": "policy",
    "insurance_policy": "policy",
    # Claim form / FNOL
    "claim_form": "claim_form",
    "claim_application": "claim_form",
    "fnol": "claim_form",
    "fnol_form": "claim_form",
    "digital_fnol": "claim_form",
    # Vehicle RC
    "rc": "rc",
    "rc_book": "rc",
    "rc_copy": "rc",
    "vehicle_registration": "rc",
    "registration_certificate": "rc",
    # Driving license (optional supporting document)
    "driving_license": "driving_license",
    "driving_licence": "driving_license",
    "driver_license": "driving_license",
    "drivers_license": "driving_license",
    "license": "driving_license",
    "licence": "driving_license",
    "dl": "driving_license",
    # FIR / Police report
    "fir": "fir",
    "fir_report": "fir",
    "police_fir": "fir",
    "police_report": "fir",
    # Repair estimate / damage assessment
    "repair_estimate": "repair_estimate",
    "estimate": "repair_estimate",
    "workshop_estimate": "repair_estimate",
    "damage_assessment": "repair_estimate",
    "damage_estimate": "repair_estimate",
    "quotation": "repair_estimate",
    # Repair invoice / bill
    "repair_invoice": "repair_invoice",
    "invoice": "repair_invoice",
    "final_invoice": "repair_invoice",
    "repair_bill": "repair_invoice",
    "tax_invoice": "repair_invoice",
    # Property ownership proof
    "ownership_proof": "ownership_proof",
    "ownership_deed": "ownership_proof",
    "title_deed": "ownership_proof",
    "property_deed": "ownership_proof",
    "lease_deed": "ownership_proof",
    "lease_agreement": "ownership_proof",
    # Incident / fire / surveyor report
    "incident_report": "incident_report",
    "incident_statement": "incident_report",
    "surveyor_report": "incident_report",
    "survey_report": "incident_report",
    "fire_report": "incident_report",
    "fire_department_report": "incident_report",
    # Incident / damage photographs
    "photo": "photo",
    "photos": "photo",
    "damage_photo": "photo",
    "damage_photos": "photo",
    "incident_photo": "photo",
    "incident_photos": "photo",
    "accident_photo": "photo",
    "accident_photos": "photo",
    "scene_photo": "photo",
    "scene_photos": "photo",
    # Fallback
    "other": "other",
}


def normalize_document_type(doc_type: Optional[str], category: str = "motor") -> str:
    """
    Normalizes legacy, frontend, and DB document type aliases to canonical identifiers.
    Preserves backward compatibility for stored records.
    """
    if not doc_type:
        return "other"
    key = doc_type.lower().strip().replace("-", "_").replace(" ", "_")
    normalized = DOCUMENT_TYPE_ALIASES.get(key, key)
    # In property claims, a fire_report or police report maps to incident_report if not already
    cat = (category or "motor").lower().strip()
    if cat == "property" and key in {"fire_report", "fire_department_report", "incident_statement"}:
        return "incident_report"
    return normalized if normalized in DOCUMENT_TYPE_LABELS else "other"


def get_required_documents(category: str) -> List[str]:
    cat = (category or "").lower().strip()
    if cat == "motor":
        return list(MOTOR_REQUIRED_DOCUMENTS)
    elif cat == "property":
        return list(PROPERTY_REQUIRED_DOCUMENTS)
    return []


def is_fir_or_incident_report_applicable(
    category: str,
    third_party_involved: bool = False,
    claim_amount: Optional[float] = None,
    has_third_party_mismatch: bool = False,
    explicit_applicable: Optional[bool] = None,
    incident_description: str = "",
) -> bool:
    """
    Determines whether a Police FIR (motor) or Fire/Police Incident Report (property)
    is applicable based on insurance category and claim circumstances.
    """
    if explicit_applicable is not None:
        return bool(explicit_applicable)

    from app.insurance.risk_config import FIR_APPLICABLE_AMOUNT_THRESHOLD

    cat = (category or "motor").lower().strip()
    desc_lower = (incident_description or "").lower()

    if cat == "motor":
        if third_party_involved or has_third_party_mismatch:
            return True
        if claim_amount is not None and claim_amount >= FIR_APPLICABLE_AMOUNT_THRESHOLD:
            return True
        if any(kw in desc_lower for kw in ("injury", "injured", "pedestrian", "theft", "stolen", "fatal", "hit and run", "hit-and-run")):
            return True
        return False

    if cat == "property":
        if third_party_involved or has_third_party_mismatch:
            return True
        if claim_amount is not None and claim_amount >= FIR_APPLICABLE_AMOUNT_THRESHOLD:
            return True
        if any(kw in desc_lower for kw in ("fire", "theft", "burglary", "arson", "explosion", "short circuit", "short-circuit")):
            return True
        return False

    return False
