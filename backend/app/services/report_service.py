from typing import List, Dict, Any, Optional
from app.utils.logger import logger

class ReportService:
    @staticmethod
    def generate_investigation_report(
        claim_number: str,
        category: str,
        customer_name: str,
        claim_amount: float,
        policy_findings: List[Dict[str, Any]],
        evidence_findings: List[Dict[str, Any]],
        risk_score: float,
        risk_category: str,
        missing_documents: List[str],
        factor_breakdown: List[Dict[str, Any]],
        complexity_level: str = "low",
        complexity_reasons: Optional[List[str]] = None,
        anomaly_results: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Synthesizes all agent outputs into a structured claim investigation report.
        Strictly provides recommendations for human officers without automated rejection.
        """
        complexity_reasons = complexity_reasons or []
        anomaly_results = anomaly_results or {}

        # Determine recommended action
        if risk_category == "high":
            recommended_action = "escalate" if risk_score >= 75.0 else "manual_investigation"
        elif missing_documents:
            recommended_action = "request_information"
        elif any(f.get("status") == "inconsistent" for f in evidence_findings):
            recommended_action = "verify_conflict"
        else:
            recommended_action = "routine_review"

        # Executive summary
        exec_summary = (
            f"ClaimGuard AI completed multi-agent evidence synthesis for {category.upper()} Claim #{claim_number} "
            f"submitted by {customer_name} for the declared amount of INR {claim_amount:,.2f}. "
            f"Risk Assessment Priority: {risk_score}/100 ({risk_category.upper()} Priority). "
            f"Claim Complexity: {complexity_level.upper()} Complexity. "
            f"Identified {len(evidence_findings)} cross-document findings and {len(missing_documents)} missing required documents. "
            f"Recommended officer action: {recommended_action.replace('_', ' ').title()}."
        )

        # Policy verdict
        if not policy_findings:
            policy_verdict = "Policy verification indicates active coverage without reported exclusionary triggers."
        else:
            p_explanations = [p.get("explanation", "") for p in policy_findings]
            policy_verdict = "Policy evaluation notes: " + " ".join(p_explanations)

        # Evidence verdict
        inconsistencies = [f for f in evidence_findings if f.get("status") == "inconsistent"]
        if inconsistencies:
            evidence_verdict = (
                f"{len(inconsistencies)} documentary conflict(s) detected across uploaded records "
                f"({', '.join([i.get('field', 'item') for i in inconsistencies])}). Corroborating receipts and timestamps require manual verification."
            )
        else:
            evidence_verdict = "Cross-document reconciliation demonstrated consistency across identifiers, dates, and billed line items."

        # Risk verdict
        risk_verdict = (
            f"Risk Assessment classified as {risk_category.upper()} ({risk_score}/100) based on {len(factor_breakdown)} weighted indicators. "
            "In accordance with ClaimGuard AI governance, this assessment is an objective documentary risk indicator, "
            "and does not constitute a fraud determination or binding insurance decision."
        )

        return {
            "executive_summary": exec_summary,
            "policy_verdict": policy_verdict,
            "evidence_verdict": evidence_verdict,
            "risk_verdict": risk_verdict,
            "recommended_action": recommended_action,
            "complexity_level": complexity_level,
            "complexity_reasons": complexity_reasons,
            "anomaly_results": anomaly_results,
            "missing_documents": missing_documents,
            "key_findings_summary": factor_breakdown
        }

report_service = ReportService()
