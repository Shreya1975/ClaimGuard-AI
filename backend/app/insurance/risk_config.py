"""
Centralized configuration for ClaimGuard AI's Explainable Evidence-Based
Weighted Risk Scoring System (0-100 scale).

All weights, maximum category caps, thresholds, risk classification bands,
and investigation recommendations live here for easy maintenance and auditing.

NOTE: These thresholds are prototype investigation-priority indicators, NOT
universal insurance underwriting requirements and NOT fraud probabilities.
"""

from typing import Dict, Any

# ---------------------------------------------------------------------------
# Category Maximum Points (must sum to 100)
# ---------------------------------------------------------------------------
CATEGORY_MAX_POINTS: Dict[str, int] = {
    "financial_inconsistencies": 30,
    "cross_document_contradictions": 30,
    "missing_mandatory_documents": 20,
    "submission_delay": 10,
    "identity_inconsistencies": 10,
}

MAX_TOTAL_RISK_SCORE: int = 100

# ---------------------------------------------------------------------------
# A. Financial Inconsistencies (Max 30 points)
# amount_ratio = claimed_amount / estimated_repair_amount
# ---------------------------------------------------------------------------
FINANCIAL_RATIO_BANDS = [
    # (max_inclusive_ratio, points, severity, label)
    (1.0, 0, "low", "Within estimated repair amount"),
    (1.5, 5, "low", "Moderately above estimated repair amount"),
    (2.0, 15, "medium", "Significantly above estimated repair amount"),
]
FINANCIAL_RATIO_OVER_2_POINTS: int = 30
FINANCIAL_RATIO_OVER_2_SEVERITY: str = "high"

# ---------------------------------------------------------------------------
# B. Cross-Document Contradictions (Max 30 points)
# ---------------------------------------------------------------------------
CONTRADICTION_POINTS: Dict[str, int] = {
    "accident_date": 10,
    "incident_date": 10,
    "accident_location": 10,
    "incident_location": 10,
    "accident_time": 5,
    "incident_time": 5,
    "third_party_involved": 5,
    "damage_description": 5,
}

# Tolerance in minutes to avoid false contradictions on approximate incident times
INCIDENT_TIME_TOLERANCE_MINUTES: int = 30

# Minimum Jaccard/token-overlap ratio before flagging equivalent locations as mismatch
LOCATION_MATCH_OVERLAP_THRESHOLD: float = 0.50

# Minimum Jaccard token overlap before flagging property address mismatch
PROPERTY_ADDRESS_OVERLAP_THRESHOLD: float = 0.40

# ---------------------------------------------------------------------------
# C. Missing Mandatory Documents (Max 20 points)
# ---------------------------------------------------------------------------
MISSING_DOC_POINTS: Dict[str, int] = {
    "fir": 10,                # Motor FIR / Police report (when applicable)
    "incident_report": 10,    # Property incident / fire / surveyor report (when applicable)
    "repair_estimate": 5,     # Initial repair estimate / damage assessment
    "photo": 5,               # Required incident / damage photographs
}

# Threshold above which an FIR / incident report is treated as applicable
# (also always applicable when third-party involvement is reported or contradicted)
FIR_APPLICABLE_AMOUNT_THRESHOLD: float = 50000.0

# ---------------------------------------------------------------------------
# D. Claim Submission Delay (Max 10 points)
# Days between incident_date and actual stored submission date (created_at)
# ---------------------------------------------------------------------------
SUBMISSION_DELAY_LOW_MAX_DAYS: int = 7       # 0-7 days -> 0 pts
SUBMISSION_DELAY_MED_MAX_DAYS: int = 30      # 8-30 days -> 5 pts
SUBMISSION_DELAY_MED_POINTS: int = 5
SUBMISSION_DELAY_HIGH_POINTS: int = 10       # > 30 days -> 10 pts

# ---------------------------------------------------------------------------
# E. Identity Inconsistencies (Max 10 points)
# ---------------------------------------------------------------------------
IDENTITY_MISMATCH_POINTS: Dict[str, int] = {
    "policyholder_identity": 5,     # Policyholder name / policy number mismatch
    "vehicle_registration": 5,      # Motor vehicle registration mismatch
    "property_identity": 5,         # Property address / insured property mismatch
}

# ---------------------------------------------------------------------------
# Risk Classification Bands & Investigation Recommendations
# ---------------------------------------------------------------------------
LOW_RISK_MAX_SCORE: int = 30        # 0 to 30 inclusive -> Low
MEDIUM_RISK_MAX_SCORE: int = 60     # >30 to 60 inclusive -> Medium
                                    # >60 to 100 inclusive -> High

RISK_RECOMMENDATIONS: Dict[str, str] = {
    "low": "Routine claim review",
    "medium": "Additional verification required",
    "high": "Refer to SIU for detailed investigation",
}

RISK_LEVEL_LABELS: Dict[str, str] = {
    "low": "Low",
    "medium": "Medium",
    "high": "High",
}

RISK_GOVERNANCE_DISCLAIMER: str = (
    "This score is a deterministic, evidence-based investigation-priority indicator "
    "(0-100 scale) derived from verified documentary checks. It is NOT a fraud probability "
    "and does NOT automatically approve or reject claims. Final decisions remain strictly "
    "with authorized human claims officers."
)

# Policy coverage finding types kept separate from fraud risk scoring
POLICY_COVERAGE_FINDING_TYPES = {
    "expired_policy",
    "policy_exclusion",
    "coverage_exclusion",
    "unverified_coverage",
}
