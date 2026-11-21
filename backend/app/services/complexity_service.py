from typing import List, Dict, Any, Tuple
from app.utils.logger import logger

class ComplexityService:
    """
    Transparent, deterministic rule-based evaluation of Insurance Claim Complexity.
    Categorizes claims into Low, Medium, and High complexity tiers.
    """

    @staticmethod
    def evaluate_complexity(
        claim_amount: float,
        category: str,
        document_count: int,
        inconsistencies: List[Dict[str, Any]],
        missing_documents: List[str],
        third_party_involved: bool = False,
        policy_exclusions_triggered: bool = False
    ) -> Dict[str, Any]:
        """
        Evaluates claim complexity based on financial exposure, documentary volume,
        parties involved, and legal/contractual contradictions.
        """
        score = 0
        reasons = []

        # 1. Financial Exposure Dimension
        if claim_amount >= 250000.0:
            score += 30
            reasons.append(f"High financial exposure: Declared loss of INR {claim_amount:,.2f} exceeds standard fast-track authority limit.")
        elif claim_amount >= 75000.0:
            score += 15
            reasons.append(f"Moderate financial exposure: Declared loss of INR {claim_amount:,.2f} requires supervisory audit.")
        else:
            reasons.append(f"Standard financial exposure: Declared loss of INR {claim_amount:,.2f} qualifies for streamlined processing.")

        # 2. Multi-Party Liability Dimension
        if third_party_involved:
            score += 25
            reasons.append("Multi-party liability: Incident involves a third-party vehicle, owner, or public entity requiring subrogation analysis.")

        # 3. Documentary Conflict & Severity Dimension
        high_severity_count = sum(1 for inc in inconsistencies if inc.get("severity") == "high")
        medium_severity_count = sum(1 for inc in inconsistencies if inc.get("severity") == "medium")
        total_inc = len(inconsistencies)

        if high_severity_count > 0:
            score += 30
            reasons.append(f"Critical discrepancies: {high_severity_count} high-severity contradiction(s) detected across primary legal documents.")
        elif total_inc >= 2:
            score += 20
            reasons.append(f"Multiple discrepancies: {total_inc} documentary conflicts requiring evidence reconciliation.")
        elif total_inc == 1:
            score += 10
            reasons.append(f"Isolated discrepancy: 1 cross-document mismatch noted for field verification.")

        # 4. Incomplete Evidence Dossier
        if len(missing_documents) >= 2:
            score += 15
            reasons.append(f"Incomplete submission: {len(missing_documents)} mandatory supporting documents remain unsubmitted.")
        elif len(missing_documents) == 1:
            score += 5
            reasons.append(f"Missing documentation: Required proof '{missing_documents[0]}' is missing.")

        # 5. Policy Terms & Endorsements Complexity
        if policy_exclusions_triggered:
            score += 20
            reasons.append("Contractual complexity: Incident peril matches specific policy exclusion or conditional endorsement.")

        # 6. Dossier Volume Dimension
        if document_count >= 6:
            score += 10
            reasons.append(f"Large document volume: {document_count} supporting records uploaded requiring extensive cross-examination.")

        # Final Tiering
        if score >= 60:
            level = "high"
            reviewer_tier = "SIU Fraud Specialist / Senior Adjuster"
        elif score >= 30:
            level = "medium"
            reviewer_tier = "Senior Claims Adjuster"
        else:
            level = "low"
            reviewer_tier = "Claims Operations Officer"

        return {
            "complexity_level": level,
            "complexity_score": min(100, score),
            "reasons": reasons,
            "recommended_reviewer_tier": reviewer_tier,
            "metrics": {
                "claim_amount": claim_amount,
                "document_count": document_count,
                "inconsistency_count": total_inc,
                "high_severity_count": high_severity_count,
                "missing_document_count": len(missing_documents),
                "third_party_involved": third_party_involved,
                "policy_exclusions_triggered": policy_exclusions_triggered
            }
        }

complexity_service = ComplexityService()
