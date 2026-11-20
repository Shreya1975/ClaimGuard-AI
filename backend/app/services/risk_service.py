from typing import List, Dict, Any, Tuple
from app.utils.logger import logger

# Configurable Risk Weights
RISK_RULE_WEIGHTS = {
    "expired_policy": 25.0,
    "reg_mismatch": 20.0,
    "address_mismatch": 20.0,
    "duplicate_invoice": 20.0,
    "amount_discrepancy": 15.0,
    "missing_document": 10.0,
    "date_mismatch": 10.0,
    "policy_exclusion": 15.0,
    "unverified_coverage": 10.0
}

class RiskService:
    @staticmethod
    def calculate_risk_score(findings: List[Dict[str, Any]], missing_documents: List[str], is_duplicate_invoice: bool = False) -> Tuple[float, str, List[Dict[str, Any]], str]:
        """
        Calculates an explainable risk score (0-100) based on verified findings and anomalies.
        Returns: (risk_score, risk_category, factor_breakdown, explanation)
        """
        raw_score = 0.0
        factors = []

        # 1. Process agent findings
        for f in findings:
            f_type = f.get("finding_type", "")
            severity = f.get("severity", "low")
            field = f.get("field", "")
            explanation = f.get("explanation", "")
            evidence = f.get("evidence_docs", [])

            weight = RISK_RULE_WEIGHTS.get(f_type, 10.0)
            if severity == "high":
                points = weight
            elif severity == "medium":
                points = weight * 0.75
            else:
                points = weight * 0.4

            raw_score += points
            factors.append({
                "rule": f"{f_type.replace('_', ' ').title()} ({field})",
                "points": round(points, 1),
                "max_points": weight,
                "reason": explanation,
                "severity": severity,
                "evidence": evidence
            })

        # 2. Process missing mandatory documents
        for doc in missing_documents:
            # Skip optional photo or routine docs from high penalty
            pts = 8.0 if doc in ["fir", "ownership_proof", "repair_invoice"] else 4.0
            raw_score += pts
            factors.append({
                "rule": f"Missing Mandatory Document: {doc}",
                "points": round(pts, 1),
                "max_points": 10.0,
                "reason": f"Required supporting document '{doc}' was not uploaded with the claim.",
                "severity": "medium" if pts >= 8.0 else "low",
                "evidence": []
            })

        # 3. Duplicate Invoice Flag
        if is_duplicate_invoice:
            pts = RISK_RULE_WEIGHTS["duplicate_invoice"]
            raw_score += pts
            factors.append({
                "rule": "Duplicate Invoice Detected",
                "points": pts,
                "max_points": pts,
                "reason": "The repair invoice number was identified in a previously submitted claim.",
                "severity": "high",
                "evidence": []
            })

        # Normalize score between 0 and 100
        normalized_score = min(100.0, max(0.0, round(raw_score, 1)))

        # Categorize
        if normalized_score < 30.0:
            category = "low"
        elif normalized_score < 60.0:
            category = "medium"
        else:
            category = "high"

        # Generate synthesis explanation
        if category == "low":
            summary_text = (
                f"Low Risk (Score: {normalized_score}/100). Claim documents demonstrate high consistency with active policy coverage "
                "and valid supporting receipts. Standard routine processing recommended."
            )
        elif category == "medium":
            flag_count = len(factors)
            summary_text = (
                f"Medium Risk (Score: {normalized_score}/100). {flag_count} operational or documentary discrepancies identified "
                "(e.g., date variance, repair estimate increase, or missing secondary attachment). "
                "Document clarification recommended prior to settlement approval."
            )
        else:
            high_sev = [fac['rule'] for fac in factors if fac.get('severity') == 'high']
            summary_text = (
                f"High Risk (Score: {normalized_score}/100). Significant discrepancies detected, including {', '.join(high_sev[:2]) or 'policy/cross-document anomalies'}. "
                "Requires comprehensive manual investigation by a senior claims adjuster. Note: A high-risk score indicates documentary inconsistency, not confirmed fraud."
            )

        return normalized_score, category, factors, summary_text

risk_service = RiskService()
