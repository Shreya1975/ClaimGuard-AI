from typing import Dict, List, Set

MOTOR_REQUIRED_DOCUMENTS: List[str] = [
    "policy",
    "claim_form",
    "rc",
    "fir",
    "repair_estimate",
    "repair_invoice",
    "photo"
]

PROPERTY_REQUIRED_DOCUMENTS: List[str] = [
    "policy",
    "claim_form",
    "ownership_proof",
    "incident_report",
    "repair_estimate",
    "repair_invoice",
    "photo"
]

DOCUMENT_TYPE_LABELS: Dict[str, str] = {
    "policy": "Insurance Policy Document",
    "claim_form": "Claim Application Form",
    "rc": "Vehicle Registration Certificate (RC)",
    "fir": "Police FIR / Accident Report",
    "repair_estimate": "Initial Repair Estimate",
    "repair_invoice": "Final Repair Invoice",
    "ownership_proof": "Property Ownership / Lease Deed",
    "incident_report": "Incident / Surveyor Report",
    "photo": "Damage Photograph",
    "other": "Other Supporting Document"
}

def get_required_documents(category: str) -> List[str]:
    cat = category.lower().strip()
    if cat == "motor":
        return MOTOR_REQUIRED_DOCUMENTS
    elif cat == "property":
        return PROPERTY_REQUIRED_DOCUMENTS
    return []
