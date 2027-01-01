from datetime import date, datetime
from typing import List, Dict, Any, Tuple, Optional, Set

from app.insurance.risk_config import (
    CATEGORY_MAX_POINTS,
    MAX_TOTAL_RISK_SCORE,
    FINANCIAL_RATIO_BANDS,
    FINANCIAL_RATIO_OVER_2_POINTS,
    FINANCIAL_RATIO_OVER_2_SEVERITY,
    CONTRADICTION_POINTS,
    MISSING_DOC_POINTS,
    SUBMISSION_DELAY_LOW_MAX_DAYS,
    SUBMISSION_DELAY_MED_MAX_DAYS,
    SUBMISSION_DELAY_MED_POINTS,
    SUBMISSION_DELAY_HIGH_POINTS,
    IDENTITY_MISMATCH_POINTS,
    LOW_RISK_MAX_SCORE,
    MEDIUM_RISK_MAX_SCORE,
    RISK_RECOMMENDATIONS,
    RISK_LEVEL_LABELS,
    RISK_GOVERNANCE_DISCLAIMER,
    POLICY_COVERAGE_FINDING_TYPES,
)
from app.insurance.document_config import (
    normalize_document_type,
    is_fir_or_incident_report_applicable,
)
from app.insurance.motor_rules import parse_date_safely, parse_currency_safely


class RiskService:
    """
    Explainable Evidence-Based Weighted Risk Scoring System (0-100 scale).

    Scoring Categories:
    - Financial inconsistencies: max 30 points
    - Cross-document contradictions: max 30 points
    - Missing mandatory documents: max 20 points
    - Claim submission delay: max 10 points
    - Identity inconsistencies: max 10 points
    Total: max 100 points

    Policy coverage eligibility findings are kept strictly separate from fraud risk scoring.
    """

    @staticmethod
    def _to_date(val: Any) -> Optional[date]:
        if val is None:
            return None
        if isinstance(val, datetime):
            return val.date()
        if isinstance(val, date):
            return val
        return parse_date_safely(str(val))

    @staticmethod
    def _classify_risk(score: int) -> Tuple[str, str, str]:
        """Returns (risk_category_lower, risk_level_label, recommendation)."""
        if score <= LOW_RISK_MAX_SCORE:
            cat = "low"
        elif score <= MEDIUM_RISK_MAX_SCORE:
            cat = "medium"
        else:
            cat = "high"
        return cat, RISK_LEVEL_LABELS[cat], RISK_RECOMMENDATIONS[cat]

    @classmethod
    def evaluate_risk(
        cls,
        findings: List[Dict[str, Any]],
        missing_documents: List[str],
        category: str = "motor",
        claimed_amount: Any = None,
        estimated_repair_amount: Any = None,
        additional_covered_expenses: Any = 0.0,
        incident_date: Any = None,
        submission_date: Any = None,
        third_party_involved: bool = False,
        fir_applicable: Optional[bool] = None,
        is_duplicate_invoice: bool = False,
        incident_description: str = "",
        policy_findings: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Deterministically computes the structured, explainable risk assessment.
        Every emitted risk factor reconciles with category_breakdown and risk_score.
        """
        cat = (category or "motor").lower().strip()
        all_findings = list(findings or [])
        if policy_findings:
            all_findings.extend(policy_findings)

        category_points: Dict[str, int] = {
            "financial_inconsistencies": 0,
            "cross_document_contradictions": 0,
            "missing_mandatory_documents": 0,
            "submission_delay": 0,
            "identity_inconsistencies": 0,
        }
        risk_factors: List[Dict[str, Any]] = []
        contradictions: List[Dict[str, Any]] = []
        coverage_issues: List[Dict[str, Any]] = []
        incomplete_reasons: List[str] = []
        assessment_complete = True

        penalized_contradictions: Set[str] = set()
        penalized_identity: Set[str] = set()
        penalized_docs: Set[str] = set()
        seen_coverage_keys: Set[tuple] = set()
        has_significant_finding = False

        # Separate policy coverage issues (kept separate from fraud risk)
        for f in all_findings:
            f_type = str(f.get("finding_type", "")).lower().strip()
            status = str(f.get("status", "")).lower().strip()
            if f_type in POLICY_COVERAGE_FINDING_TYPES and status in {"inconsistent", "flagged"}:
                ckey = (f_type, str(f.get("field", "")))
                if ckey not in seen_coverage_keys:
                    seen_coverage_keys.add(ckey)
                    coverage_issues.append({
                        "finding_type": f_type,
                        "field": f.get("field", ""),
                        "severity": f.get("severity", "high"),
                        "explanation": f.get("explanation", ""),
                        "evidence_docs": f.get("evidence_docs", []),
                    })

        # ------------------------------------------------------------------
        # A. Financial Inconsistencies (max 30 points)
        # amount_ratio = claimed_amount / estimated_repair_amount
        # ------------------------------------------------------------------
        amount_ratio: Optional[float] = None
        claimed_val = parse_currency_safely(claimed_amount)
        est_val = parse_currency_safely(estimated_repair_amount)
        extra_val = parse_currency_safely(additional_covered_expenses) or 0.0
        if extra_val < 0:
            extra_val = 0.0

        if claimed_val is None or est_val is None:
            assessment_complete = False
            incomplete_reasons.append(
                "Financial ratio could not be calculated because claimed amount or estimated repair amount is missing/invalid. Manual verification required."
            )
        elif claimed_val < 0 or est_val <= 0:
            assessment_complete = False
            incomplete_reasons.append(
                f"Financial ratio could not be calculated due to invalid amount values (claimed: {claimed_val}, estimated: {est_val}). Manual verification required."
            )
        else:
            adjusted_claimed = max(0.0, claimed_val - extra_val)
            raw_ratio = adjusted_claimed / est_val
            amount_ratio = round(raw_ratio, 2)

            fin_points = 0
            fin_severity = "low"
            fin_label = "Within estimated repair amount"

            matched_band = False
            for max_ratio, pts, sev, label in FINANCIAL_RATIO_BANDS:
                if raw_ratio <= max_ratio:
                    fin_points = pts
                    fin_severity = sev
                    fin_label = label
                    matched_band = True
                    break
            if not matched_band:
                fin_points = FINANCIAL_RATIO_OVER_2_POINTS
                fin_severity = FINANCIAL_RATIO_OVER_2_SEVERITY
                fin_label = "Excessive claimed amount"

            fin_points = min(fin_points, CATEGORY_MAX_POINTS["financial_inconsistencies"])
            category_points["financial_inconsistencies"] = fin_points

            if fin_points > 0:
                extra_note = (
                    f" (after accounting for INR {extra_val:,.2f} in documented additional covered expenses)"
                    if extra_val > 0
                    else ""
                )
                reason_text = (
                    f"Claimed amount (INR {claimed_val:,.2f}) is {amount_ratio:.2f} times the estimated repair amount "
                    f"(INR {est_val:,.2f}){extra_note}. This is an investigation indicator, not proof of fraud."
                )
                if fin_points >= 15:
                    has_significant_finding = True
                risk_factors.append({
                    "factor": fin_label,
                    "rule": fin_label,
                    "category": "financial_inconsistencies",
                    "points": fin_points,
                    "max_points": CATEGORY_MAX_POINTS["financial_inconsistencies"],
                    "severity": fin_severity.title(),
                    "explanation": reason_text,
                    "reason": reason_text,
                    "evidence": [],
                })

        # ------------------------------------------------------------------
        # B. Cross-Document Contradictions (max 30 points)
        # E. Identity Inconsistencies (max 10 points)
        # ------------------------------------------------------------------
        has_tp_mismatch = False
        for f in all_findings:
            status = str(f.get("status", "")).lower().strip()
            if status not in {"inconsistent", "flagged"}:
                continue

            f_type = str(f.get("finding_type", "")).lower().strip()
            field = str(f.get("field", "")).lower().strip()
            explanation = f.get("explanation", "")
            evidence = f.get("evidence_docs", [])

            # Skip policy coverage findings (kept separate) and financial findings (scored in Category A)
            if f_type in POLICY_COVERAGE_FINDING_TYPES or f_type == "amount_discrepancy":
                continue

            # Duplicate invoice flag triggers mandatory manual/SIU review
            if f_type == "duplicate_invoice":
                has_significant_finding = True
                contradictions.append({
                    "finding_type": f_type,
                    "field": field or "invoice_number",
                    "submitted_value": f.get("expected_value"),
                    "extracted_value": f.get("found_value"),
                    "source_document": f.get("source_document") or (evidence[0].get("document") if evidence else None),
                    "severity": f.get("severity", "high"),
                    "explanation": explanation,
                })
                continue

            # --- Category E: Identity Inconsistencies (max 10 pts) ---
            if f_type in {"identity_mismatch", "policy_number_mismatch"} or field in {"customer_name", "policy_number"}:
                slot = "policyholder_identity"
                if slot not in penalized_identity:
                    penalized_identity.add(slot)
                    pts = IDENTITY_MISMATCH_POINTS[slot]
                    allowed = CATEGORY_MAX_POINTS["identity_inconsistencies"] - category_points["identity_inconsistencies"]
                    pts = min(pts, allowed)
                    if pts > 0:
                        category_points["identity_inconsistencies"] += pts
                        has_significant_finding = True
                        label = "Verified policyholder identity mismatch"
                        risk_factors.append({
                            "factor": label,
                            "rule": label,
                            "category": "identity_inconsistencies",
                            "points": pts,
                            "max_points": IDENTITY_MISMATCH_POINTS[slot],
                            "severity": "High",
                            "explanation": explanation or "Verified policyholder name or policy number differs across documents.",
                            "reason": explanation or "Verified policyholder name or policy number differs across documents.",
                            "evidence": evidence,
                        })
                        contradictions.append({
                            "finding_type": f_type or "identity_mismatch",
                            "field": field or "customer_name",
                            "submitted_value": f.get("expected_value"),
                            "extracted_value": f.get("found_value"),
                            "source_document": f.get("source_document") or (evidence[0].get("document") if evidence else None),
                            "severity": f.get("severity", "high"),
                            "explanation": explanation,
                        })
                continue

            if f_type == "reg_mismatch" or field == "vehicle_registration":
                slot = "vehicle_registration"
                if slot not in penalized_identity:
                    penalized_identity.add(slot)
                    pts = IDENTITY_MISMATCH_POINTS[slot]
                    allowed = CATEGORY_MAX_POINTS["identity_inconsistencies"] - category_points["identity_inconsistencies"]
                    pts = min(pts, allowed)
                    if pts > 0:
                        category_points["identity_inconsistencies"] += pts
                        has_significant_finding = True
                        label = "Verified vehicle registration mismatch"
                        risk_factors.append({
                            "factor": label,
                            "rule": label,
                            "category": "identity_inconsistencies",
                            "points": pts,
                            "max_points": IDENTITY_MISMATCH_POINTS[slot],
                            "severity": "High",
                            "explanation": explanation or "Verified vehicle registration number differs across documents.",
                            "reason": explanation or "Verified vehicle registration number differs across documents.",
                            "evidence": evidence,
                        })
                        contradictions.append({
                            "finding_type": f_type or "reg_mismatch",
                            "field": field or "vehicle_registration",
                            "submitted_value": f.get("expected_value"),
                            "extracted_value": f.get("found_value"),
                            "source_document": f.get("source_document") or (evidence[0].get("document") if evidence else None),
                            "severity": f.get("severity", "high"),
                            "explanation": explanation,
                        })
                continue

            if f_type == "address_mismatch" or field == "property_address":
                slot = "property_identity"
                if slot not in penalized_identity:
                    penalized_identity.add(slot)
                    pts = IDENTITY_MISMATCH_POINTS[slot]
                    allowed = CATEGORY_MAX_POINTS["identity_inconsistencies"] - category_points["identity_inconsistencies"]
                    pts = min(pts, allowed)
                    if pts > 0:
                        category_points["identity_inconsistencies"] += pts
                        has_significant_finding = True
                        label = "Verified property identity mismatch"
                        risk_factors.append({
                            "factor": label,
                            "rule": label,
                            "category": "identity_inconsistencies",
                            "points": pts,
                            "max_points": IDENTITY_MISMATCH_POINTS[slot],
                            "severity": "High",
                            "explanation": explanation or "Verified insured property address differs across documents.",
                            "reason": explanation or "Verified insured property address differs across documents.",
                            "evidence": evidence,
                        })
                        contradictions.append({
                            "finding_type": f_type or "address_mismatch",
                            "field": field or "property_address",
                            "submitted_value": f.get("expected_value"),
                            "extracted_value": f.get("found_value"),
                            "source_document": f.get("source_document") or (evidence[0].get("document") if evidence else None),
                            "severity": f.get("severity", "high"),
                            "explanation": explanation,
                        })
                continue

            # --- Category B: Cross-Document Contradictions (max 30 pts) ---
            slot = None
            label = None
            sev_label = "Medium"
            if f_type == "date_mismatch" or field in {"accident_date", "incident_date", "loss_date", "date"}:
                slot = "accident_date"
                label = "Incident date mismatch" if cat == "property" else "Accident date mismatch"
                sev_label = "Medium"
            elif f_type == "location_mismatch" or field in {"accident_location", "incident_location", "location"}:
                slot = "accident_location"
                label = "Incident location mismatch" if cat == "property" else "Accident location mismatch"
                sev_label = "Medium"
            elif f_type == "time_mismatch" or field in {"accident_time", "incident_time", "time"}:
                slot = "accident_time"
                label = "Incident time mismatch" if cat == "property" else "Accident time mismatch"
                sev_label = "Medium"
            elif f_type == "third_party_mismatch" or field == "third_party_involved":
                slot = "third_party_involved"
                label = "Third-party involvement mismatch"
                sev_label = "Medium"
                has_tp_mismatch = True
            elif f_type == "damage_description_mismatch" or field == "damage_description":
                slot = "damage_description"
                label = "Damage description mismatch"
                sev_label = "Medium"

            if slot and slot not in penalized_contradictions:
                penalized_contradictions.add(slot)
                raw_pts = CONTRADICTION_POINTS[slot]
                allowed = CATEGORY_MAX_POINTS["cross_document_contradictions"] - category_points["cross_document_contradictions"]
                pts = min(raw_pts, allowed)
                if pts > 0:
                    category_points["cross_document_contradictions"] += pts
                    has_significant_finding = True
                    risk_factors.append({
                        "factor": label,
                        "rule": label,
                        "category": "cross_document_contradictions",
                        "points": pts,
                        "max_points": raw_pts,
                        "severity": sev_label,
                        "explanation": explanation or f"Verified contradiction detected for {field}.",
                        "reason": explanation or f"Verified contradiction detected for {field}.",
                        "evidence": evidence,
                    })
                    contradictions.append({
                        "finding_type": f_type,
                        "field": field,
                        "submitted_value": f.get("expected_value"),
                        "extracted_value": f.get("found_value"),
                        "source_document": f.get("source_document") or (evidence[0].get("document") if evidence else None),
                        "severity": f.get("severity", "medium"),
                        "explanation": explanation,
                    })

        if is_duplicate_invoice and not any(c.get("finding_type") == "duplicate_invoice" for c in contradictions):
            has_significant_finding = True
            contradictions.append({
                "finding_type": "duplicate_invoice",
                "field": "invoice_number",
                "submitted_value": "Unique Invoice Identifier",
                "extracted_value": "Duplicate Invoice Detected",
                "source_document": None,
                "severity": "high",
                "explanation": "Repair invoice number matches a previously submitted or duplicated invoice record.",
            })

        # ------------------------------------------------------------------
        # C. Missing Mandatory Documents (max 20 points)
        # ------------------------------------------------------------------
        fir_is_applicable = is_fir_or_incident_report_applicable(
            category=cat,
            third_party_involved=bool(third_party_involved),
            claim_amount=claimed_val,
            has_third_party_mismatch=has_tp_mismatch,
            explicit_applicable=fir_applicable,
            incident_description=incident_description,
        )

        normalized_missing: List[str] = []
        seen_missing: Set[str] = set()
        for raw_doc in (missing_documents or []):
            nd = normalize_document_type(raw_doc, cat)
            if nd in seen_missing:
                continue
            seen_missing.add(nd)
            # Do not penalize optional documents or non-applicable FIR/incident_report
            if nd in {"driving_license", "other", "claim_form"}:
                continue
            if nd in {"fir", "incident_report"} and not fir_is_applicable:
                continue
            normalized_missing.append(nd)

            if nd in MISSING_DOC_POINTS and nd not in penalized_docs:
                penalized_docs.add(nd)
                raw_pts = MISSING_DOC_POINTS[nd]
                allowed = CATEGORY_MAX_POINTS["missing_mandatory_documents"] - category_points["missing_mandatory_documents"]
                pts = min(raw_pts, allowed)
                if pts > 0:
                    category_points["missing_mandatory_documents"] += pts
                    if nd == "fir":
                        label = "Missing mandatory FIR"
                        desc = "Applicable police FIR / accident report was not provided."
                        sev = "Medium"
                    elif nd == "incident_report":
                        label = "Missing mandatory incident report"
                        desc = "Applicable fire / police / surveyor incident report was not provided."
                        sev = "Medium"
                    elif nd == "repair_estimate":
                        label = "Missing required repair estimate"
                        desc = "Required repair estimate or damage assessment document is missing."
                        sev = "Low"
                    else:
                        label = "Missing required incident photographs"
                        desc = "Required accident or damage scene photographs are missing."
                        sev = "Low"
                    risk_factors.append({
                        "factor": label,
                        "rule": label,
                        "category": "missing_mandatory_documents",
                        "points": pts,
                        "max_points": raw_pts,
                        "severity": sev,
                        "explanation": desc,
                        "reason": desc,
                        "evidence": [],
                    })

        # ------------------------------------------------------------------
        # D. Claim Submission Delay (max 10 points)
        # Uses actual stored submission_date rather than today's date
        # ------------------------------------------------------------------
        submission_delay_days: Optional[int] = None
        inc_d = cls._to_date(incident_date)
        sub_d = cls._to_date(submission_date)

        if inc_d is None or sub_d is None:
            assessment_complete = False
            incomplete_reasons.append(
                "Claim submission delay could not be calculated due to missing incident or submission date. Manual verification required."
            )
        else:
            delay_days = (sub_d - inc_d).days
            submission_delay_days = delay_days
            if delay_days < 0:
                assessment_complete = False
                incomplete_reasons.append(
                    f"Incident date ({inc_d}) is after the stored claim submission date ({sub_d}). Verify date accuracy manually."
                )
            elif delay_days <= SUBMISSION_DELAY_LOW_MAX_DAYS:
                category_points["submission_delay"] = 0
            elif delay_days <= SUBMISSION_DELAY_MED_MAX_DAYS:
                pts = min(SUBMISSION_DELAY_MED_POINTS, CATEGORY_MAX_POINTS["submission_delay"])
                category_points["submission_delay"] = pts
                reason_text = (
                    f"Claim was submitted {delay_days} days after the incident ({inc_d} to {sub_d}), "
                    f"within the {SUBMISSION_DELAY_LOW_MAX_DAYS + 1}-{SUBMISSION_DELAY_MED_MAX_DAYS} day prototype delay band."
                )
                risk_factors.append({
                    "factor": "Delayed claim submission",
                    "rule": "Delayed claim submission",
                    "category": "submission_delay",
                    "points": pts,
                    "max_points": CATEGORY_MAX_POINTS["submission_delay"],
                    "severity": "Low",
                    "explanation": reason_text,
                    "reason": reason_text,
                    "evidence": [],
                })
            else:
                pts = min(SUBMISSION_DELAY_HIGH_POINTS, CATEGORY_MAX_POINTS["submission_delay"])
                category_points["submission_delay"] = pts
                reason_text = (
                    f"Claim was submitted {delay_days} days after the incident ({inc_d} to {sub_d}), "
                    f"exceeding {SUBMISSION_DELAY_MED_MAX_DAYS} days (prototype risk indicator, not a universal policy requirement)."
                )
                risk_factors.append({
                    "factor": "Significant claim submission delay",
                    "rule": "Significant claim submission delay",
                    "category": "submission_delay",
                    "points": pts,
                    "max_points": CATEGORY_MAX_POINTS["submission_delay"],
                    "severity": "Medium",
                    "explanation": reason_text,
                    "reason": reason_text,
                    "evidence": [],
                })

        # ------------------------------------------------------------------
        # Final Score Reconciliation (0 - 100)
        # ------------------------------------------------------------------
        total_score = sum(
            min(category_points[k], CATEGORY_MAX_POINTS[k])
            for k in CATEGORY_MAX_POINTS
        )
        final_score = int(max(0, min(MAX_TOTAL_RISK_SCORE, total_score)))

        risk_category, risk_level, recommendation = cls._classify_risk(final_score)

        critical_missing = any(d in {"fir", "incident_report", "policy", "rc", "ownership_proof"} for d in normalized_missing)
        human_review_required = bool(
            final_score > LOW_RISK_MAX_SCORE
            or has_significant_finding
            or not assessment_complete
            or len(coverage_issues) > 0
            or critical_missing
        )

        # Allow explicit manual-review recommendation even when numerical score is low
        if risk_category == "low" and human_review_required:
            recommendation = "Manual verification required despite low numerical score"

        # Build human-readable summary explanation (never fraud probability)
        if not assessment_complete:
            summary_text = (
                f"{risk_level} Risk (Score: {final_score}/100, Incomplete Assessment). "
                f"One or more inputs could not be verified: {'; '.join(incomplete_reasons)} "
                f"Recommendation: {recommendation}."
            )
        elif risk_category == "low" and not human_review_required:
            summary_text = (
                f"Low Risk (Score: {final_score}/100). Claim details and submitted evidence appear consistent "
                f"with no material contradictions, financial discrepancies, or missing mandatory documents. "
                f"Recommendation: {recommendation}."
            )
        elif risk_category == "low":
            summary_text = (
                f"Low Risk (Score: {final_score}/100). Although the numerical score is low, manual review is flagged "
                f"due to unresolved contradictions, missing critical evidence, or policy coverage notes. "
                f"Recommendation: {recommendation}."
            )
        elif risk_category == "medium":
            summary_text = (
                f"Medium Risk (Score: {final_score}/100). {len(risk_factors)} weighted indicator(s) identified "
                f"requiring officer clarification or supporting proof. {RISK_GOVERNANCE_DISCLAIMER} "
                f"Recommendation: {recommendation}."
            )
        else:
            summary_text = (
                f"High Risk (Score: {final_score}/100). Elevated investigation priority based on "
                f"{len(risk_factors)} weighted indicator(s) across verified evidence checks. "
                f"{RISK_GOVERNANCE_DISCLAIMER} Recommendation: {recommendation}."
            )

        return {
            "risk_score": final_score,
            "risk_category": risk_category,
            "risk_level": risk_level,
            "assessment_complete": assessment_complete,
            "incomplete_reasons": incomplete_reasons,
            "amount_ratio": amount_ratio,
            "submission_delay_days": submission_delay_days,
            "category_breakdown": category_points,
            "category_max_points": dict(CATEGORY_MAX_POINTS),
            "risk_factors": risk_factors,
            "factor_breakdown": risk_factors,
            "contradictions": contradictions,
            "missing_documents": normalized_missing,
            "coverage_issues": coverage_issues,
            "recommendation": recommendation,
            "human_review_required": human_review_required,
            "explanation": summary_text,
            "governance_disclaimer": RISK_GOVERNANCE_DISCLAIMER,
        }

    @classmethod
    def calculate_risk_score(
        cls,
        findings: List[Dict[str, Any]],
        missing_documents: List[str],
        is_duplicate_invoice: bool = False,
        **kwargs: Any,
    ) -> Tuple[float, str, List[Dict[str, Any]], str]:
        """
        Backwards-compatible tuple wrapper delegating directly to evaluate_risk().
        Returns: (risk_score, risk_category, risk_factors, explanation)
        """
        result = cls.evaluate_risk(
            findings=findings,
            missing_documents=missing_documents,
            is_duplicate_invoice=is_duplicate_invoice,
            **kwargs,
        )
        return (
            float(result["risk_score"]),
            result["risk_category"],
            result["risk_factors"],
            result["explanation"],
        )


risk_service = RiskService()
