from typing import List, Dict, Any, Optional
from app.core.config import settings
from app.insurance.risk_config import RISK_RECOMMENDATIONS, RISK_LEVEL_LABELS, RISK_GOVERNANCE_DISCLAIMER
from app.utils.logger import logger


class ReportService:
    @staticmethod
    def _polish_summary_with_gemini(deterministic_summary: str, facts: Dict[str, Any]) -> Optional[str]:
        """
        Optionally uses Gemini to produce a concise, readable executive summary strictly
        grounded in verified deterministic facts. Gemini MUST NOT invent findings or alter
        the deterministic risk score.
        """
        if not settings.GEMINI_API_KEY:
            return None
        try:
            import google.generativeai as genai
            genai.configure(api_key=settings.GEMINI_API_KEY)
            model = genai.GenerativeModel("gemini-1.5-flash")
            prompt = f"""Rewrite the following insurance claim investigation summary in clear, professional, objective prose (3-4 sentences max).
STRICT RULES:
- Do NOT change the numeric risk score ({facts.get('risk_score')}/100) or risk level ({facts.get('risk_level')}).
- Do NOT invent new findings, documents, or accusations.
- Do NOT describe the risk score as a fraud probability.
- Do NOT recommend automatic approval or rejection.

Draft summary:
{deterministic_summary}

Verified facts:
- Category breakdown: {facts.get('category_breakdown')}
- Amount ratio: {facts.get('amount_ratio')}
- Submission delay (days): {facts.get('submission_delay_days')}
- Missing documents: {facts.get('missing_documents')}
- Assessment complete: {facts.get('assessment_complete')}
- Recommendation: {facts.get('recommendation')}
"""
            resp = model.generate_content(prompt)
            text = (resp.text or "").strip()
            if text and str(int(round(facts.get("risk_score", 0)))) in text:
                return text
        except Exception as e:
            logger.warning(f"Gemini report summary polish skipped: {e}")
        return None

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
        risk_details: Optional[Dict[str, Any]] = None,
        extracted_by_doc: Optional[Dict[str, Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Synthesizes all 5 agents' outputs into a structured, explainable investigation report.
        Contains zero references to Isolation Forest, ML anomaly scores, or historical percentiles.
        Strictly provides recommendations for human officers without automated rejection.
        """
        complexity_reasons = complexity_reasons or []
        risk_details = dict(risk_details or {})
        extracted_by_doc = extracted_by_doc or {}

        cat_key = (risk_category or "low").lower().strip()
        risk_level = risk_details.get("risk_level") or RISK_LEVEL_LABELS.get(cat_key, "Low")
        assessment_complete = risk_details.get("assessment_complete", True)
        amount_ratio = risk_details.get("amount_ratio")
        submission_delay_days = risk_details.get("submission_delay_days")
        category_breakdown = risk_details.get("category_breakdown") or {}
        human_review_required = bool(
            risk_details.get("human_review_required", cat_key in {"medium", "high"} or bool(missing_documents) or not assessment_complete)
        )
        recommendation = risk_details.get("recommendation") or RISK_RECOMMENDATIONS.get(cat_key, "Routine claim review")
        coverage_issues = risk_details.get("coverage_issues") or []

        # Map to concise recommended_action code for workflow compatibility
        if cat_key == "high":
            recommended_action = "escalate"
        elif cat_key == "medium":
            recommended_action = "manual_investigation"
        elif missing_documents:
            recommended_action = "request_information"
        elif any(f.get("status") == "inconsistent" for f in evidence_findings) or not assessment_complete or coverage_issues:
            recommended_action = "verify_conflict"
        else:
            recommended_action = "routine_review"

        score_display = int(round(risk_score)) if float(risk_score).is_integer() else round(float(risk_score), 1)
        ratio_str = f"{amount_ratio:.2f}x" if amount_ratio is not None else "N/A (incomplete financial data)"
        delay_str = f"{submission_delay_days} days" if submission_delay_days is not None else "N/A"
        completeness_str = "Complete" if assessment_complete else "Incomplete (manual verification required)"

        exec_summary = (
            f"ClaimGuard AI completed 5-agent evidence-based evaluation for {category.upper()} Claim #{claim_number} "
            f"submitted by {customer_name} for INR {claim_amount:,.2f}. "
            f"Explainable Risk Score: {score_display}/100 ({risk_level} Risk). "
            f"Assessment Status: {completeness_str}. "
            f"Financial Amount Ratio: {ratio_str}. Submission Delay: {delay_str}. "
            f"Detected {len([f for f in evidence_findings if f.get('status') in {'inconsistent', 'flagged'}])} contradiction(s) "
            f"and {len(missing_documents)} missing mandatory document(s). "
            f"Human Review Required: {'Yes' if human_review_required else 'No (routine officer sign-off)'}. "
            f"Recommendation: {recommendation}."
        )

        # Optional Gemini readability polish (never modifies risk score or findings)
        polished = ReportService._polish_summary_with_gemini(
            exec_summary,
            {
                "risk_score": score_display,
                "risk_level": risk_level,
                "category_breakdown": category_breakdown,
                "amount_ratio": amount_ratio,
                "submission_delay_days": submission_delay_days,
                "missing_documents": missing_documents,
                "assessment_complete": assessment_complete,
                "recommendation": recommendation,
            },
        )
        if polished:
            exec_summary = polished

        # Policy coverage verdict (kept separate from fraud risk scoring)
        inconsistent_policy = [p for p in policy_findings if p.get("status") in {"inconsistent", "flagged"}]
        if inconsistent_policy:
            policy_verdict = (
                "Policy coverage eligibility notes (evaluated separately from fraud risk): "
                + " ".join(p.get("explanation", "") for p in inconsistent_policy)
            )
        elif policy_findings:
            policy_verdict = (
                "Policy coverage verification: "
                + " ".join(p.get("explanation", "") for p in policy_findings)
            )
        else:
            policy_verdict = "Policy verification indicates active coverage without reported exclusionary triggers."

        # Cross-document evidence verdict
        inconsistencies = [f for f in evidence_findings if f.get("status") in {"inconsistent", "flagged"}]
        if inconsistencies:
            fields_list = ", ".join(sorted({i.get("field", "item") for i in inconsistencies}))
            evidence_verdict = (
                f"{len(inconsistencies)} verified cross-document contradiction(s) detected ({fields_list}). "
                "Supporting source documents require officer verification."
            )
        elif missing_documents:
            evidence_verdict = (
                f"No direct document contradictions detected, however {len(missing_documents)} mandatory document(s) "
                f"are missing ({', '.join(missing_documents)})."
            )
        else:
            evidence_verdict = "Cross-document reconciliation showed consistency across checked identifiers, dates, times, locations, and amounts."

        # Explainable risk verdict
        breakdown_parts = [f"{k.replace('_', ' ').title()}: {v}" for k, v in category_breakdown.items()]
        breakdown_text = "; ".join(breakdown_parts) if breakdown_parts else "No weighted risk points recorded"
        risk_verdict = (
            f"Explainable Risk Assessment classified as {risk_level} ({score_display}/100). "
            f"Category contributions: {breakdown_text}. "
            f"Recommendation: {recommendation}. {RISK_GOVERNANCE_DISCLAIMER}"
        )

        # Structured extracted document summary
        extracted_summary = [
            {
                "document_type": dt,
                "document_name": info.get("document_name", dt),
                "fields_extracted": [k for k in info.keys() if k not in {"document_name", "document_type", "page"}],
            }
            for dt, info in extracted_by_doc.items()
        ]

        # Store structured risk details inside anomaly_results column for backward DB compatibility
        structured_metadata = {
            **risk_details,
            "risk_score": score_display,
            "risk_level": risk_level,
            "risk_category": cat_key,
            "assessment_complete": assessment_complete,
            "amount_ratio": amount_ratio,
            "submission_delay_days": submission_delay_days,
            "category_breakdown": category_breakdown,
            "recommendation": recommendation,
            "human_review_required": human_review_required,
            "extracted_documents_summary": extracted_summary,
            "contradictions_count": len(inconsistencies),
            "coverage_issues": coverage_issues,
            "scoring_model": "evidence_based_weighted_scoring_v1",
        }

        return {
            "executive_summary": exec_summary,
            "policy_verdict": policy_verdict,
            "evidence_verdict": evidence_verdict,
            "risk_verdict": risk_verdict,
            "recommended_action": recommended_action,
            "complexity_level": complexity_level,
            "complexity_reasons": complexity_reasons,
            "anomaly_results": structured_metadata,
            "missing_documents": missing_documents,
            "key_findings_summary": factor_breakdown,
        }


report_service = ReportService()
