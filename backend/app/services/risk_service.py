from typing import List, Dict, Any, Tuple, Optional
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
    "unverified_coverage": 10.0,
    "ml_anomaly_outlier": 10.0
}

class RiskService:
    @staticmethod
    def calculate_risk_score(
        findings: List[Dict[str, Any]],
        missing_documents: List[str],
        is_duplicate_invoice: bool = False,
        ml_anomaly_result: Optional[Dict[str, Any]] = None
    ) -> Tuple[float, str, List[Dict[str, Any]], str]:
        """
        Calculates an explainable risk score (0-100) based on verified findings,
        missing documents, duplicate invoices, and ML anomaly outlier signals.
        Avoids double counting and explicitly presents the score as an investigation
        priority indicator rather than a fraud probability.
        
        Returns: (risk_score, risk_category, factor_breakdown, explanation)
        """
        raw_score = 0.0
        factors = []
        penalized_issues = set()

        # 1. Process agent findings without double counting
        for f in findings:
            f_type = f.get("finding_type", "")
            severity = f.get("severity", "low")
            field = f.get("field", "")
            explanation = f.get("explanation", "")
            evidence = f.get("evidence_docs", [])

            issue_key = f"{f_type}:{field}"
            if issue_key in penalized_issues:
                continue
            penalized_issues.add(issue_key)

            weight = RISK_RULE_WEIGHTS.get(f_type, 10.0)
            if severity == "high":
                points = weight
            elif severity == "medium":
                points = weight * 0.75
            else:
                points = weight * 0.4

            raw_score += points
            rule_name = f"{f_type.replace('_', ' ').title()} ({field.replace('_', ' ').title()})" if field else f_type.replace('_', ' ').title()
            factors.append({
                "rule": rule_name,
                "points": round(points, 1),
                "max_points": weight,
                "reason": explanation,
                "severity": severity,
                "evidence": evidence
            })

        # 2. Process missing mandatory documents
        for doc in missing_documents:
            doc_key = f"missing:{doc}"
            if doc_key in penalized_issues:
                continue
            penalized_issues.add(doc_key)

            pts = 8.0 if doc in ["fir", "ownership_proof", "repair_invoice", "rc"] else 4.0
            raw_score += pts
            factors.append({
                "rule": f"Missing Required Document: {doc.replace('_', ' ').title()}",
                "points": round(pts, 1),
                "max_points": 10.0,
                "reason": f"Mandatory supporting proof '{doc.replace('_', ' ')}' was omitted from claim submission.",
                "severity": "medium" if pts >= 8.0 else "low",
                "evidence": []
            })

        # 3. Duplicate Invoice Flag (avoid double count if already caught in findings)
        if is_duplicate_invoice and "duplicate_invoice:invoice_number" not in penalized_issues:
            pts = RISK_RULE_WEIGHTS["duplicate_invoice"]
            raw_score += pts
            factors.append({
                "rule": "Duplicate Invoice Detected Across Claims",
                "points": pts,
                "max_points": pts,
                "reason": "The submitted repair invoice number was identified in a separate historic claim file.",
                "severity": "high",
                "evidence": []
            })
            penalized_issues.add("duplicate_invoice:invoice_number")

        # 4. Machine Learning Anomaly Outlier Factor (Isolation Forest)
        if ml_anomaly_result and ml_anomaly_result.get("is_anomaly"):
            top_feats = ml_anomaly_result.get("contributing_features", [])
            has_amount_anomaly = any("amount" in str(tf.get("feature", "")).lower() or "ratio" in str(tf.get("feature", "")).lower() for tf in top_feats)
            has_amount_discrepancy_rule = any("amount_discrepancy" in p for p in penalized_issues)

            if has_amount_anomaly and has_amount_discrepancy_rule and len(top_feats) <= 1:
                # Corroborating evidence without duplicate penalty
                factors.append({
                    "rule": "Machine Learning Anomaly (Corroborating Isolation Forest Outlier)",
                    "points": 0.0,
                    "max_points": RISK_RULE_WEIGHTS["ml_anomaly_outlier"],
                    "reason": "Isolation Forest confirms statistical amount outlier corroborating rule-based discrepancy (deduplicated to prevent double counting).",
                    "severity": "low",
                    "evidence": []
                })
            else:
                ml_pts = RISK_RULE_WEIGHTS["ml_anomaly_outlier"]
                raw_score += ml_pts
                feat_desc = "; ".join([tf.get("interpretation", "") for tf in top_feats[:2]]) if top_feats else "Multivariate statistical deviation"
                factors.append({
                    "rule": "Machine Learning Anomaly (Isolation Forest Outlier)",
                    "points": ml_pts,
                    "max_points": ml_pts,
                    "reason": f"Statistical outlier detected by Isolation Forest. Contributing deviations: {feat_desc}.",
                    "severity": "medium",
                    "evidence": []
                })

        # Normalize score strictly between 0 and 100
        normalized_score = min(100.0, max(0.0, round(raw_score, 1)))

        # Categorize
        if normalized_score < 30.0:
            category = "low"
        elif normalized_score < 60.0:
            category = "medium"
        else:
            category = "high"

        # Generate transparent synthesis explanation
        if category == "low":
            summary_text = (
                f"Low Risk (Score: {normalized_score}/100). The claim documents exhibit high consistency with the active policy schedule, "
                "with valid invoices and no significant anomalies. Streamlined review recommended."
            )
        elif category == "medium":
            flag_count = len(factors)
            summary_text = (
                f"Medium Risk (Score: {normalized_score}/100). {flag_count} operational or documentary discrepancies identified "
                "that require adjuster clarification or document resubmission before authorization."
            )
        else:
            high_count = sum(1 for f in factors if f["severity"] == "high")
            summary_text = (
                f"High Risk (Score: {normalized_score}/100). Elevated investigation priority due to {high_count} high-severity finding(s) "
                "or multiple documentary contradictions. In accordance with platform governance, this score serves as an investigation-priority "
                "indicator and must not be interpreted as an accusation of fraud or automated decision."
            )

        return normalized_score, category, factors, summary_text

risk_service = RiskService()
