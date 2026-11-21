# ClaimGuard AI 2.0 – REST API Documentation

## 1. Overview & Authentication

ClaimGuard AI 2.0 exposes a modular RESTful API built on **FastAPI**. All endpoints are versioned under `/api/` and return standard JSON payloads.

### Base URL
- Local Development: `http://localhost:8000/api`
- Docker Deployment: `http://localhost:8000/api` (or proxied via Nginx at `http://localhost:3000/api`)

### Authentication Mechanism
Authentication uses **OAuth2 with Bearer Tokens (JWT)**.
Include the bearer token in the HTTP `Authorization` header for all protected endpoints:
```http
Authorization: Bearer <your_jwt_access_token>
```

---

## 2. Authentication Endpoints

### 2.1. Register User
`POST /api/auth/register`
Creates a new claims officer or investigator account.

### 2.2. Login
`POST /api/auth/login`
Authenticates credentials and returns a JWT access token.

### 2.3. Current User Profile
`GET /api/auth/me`
Retrieves user profile and assigned role (`officer`, `investigator`, `admin`).

---

## 3. Intelligent FNOL & Claims Endpoints

### 3.1. Submit First Notice of Loss (FNOL)
`POST /api/claims/fnol`
Registers a new insurance claim with initial loss details and liability telemetry.

**Request Body:**
```json
{
  "customer_name": "Rajesh Kumar",
  "contact_email": "rajesh.kumar@example.com",
  "contact_phone": "+91 98201 44552",
  "policy_number": "POL-MOT-2026-9011",
  "category": "motor",
  "incident_date": "2026-10-12",
  "incident_time": "14:30",
  "incident_location": "Western Express Highway, Andheri, Mumbai",
  "incident_description": "Vehicle collision while turning left during traffic.",
  "estimated_damage_amount": 45000.0,
  "claim_amount": 43500.0,
  "third_party_involved": false,
  "third_party_details": {},
  "details": {
    "vehicle_registration": "MH02CB4510",
    "vehicle_model": "Maruti Suzuki Swift"
  }
}
```

**Response (201 Created):**
```json
{
  "claim_id": 1,
  "claim_number": "CLM-2026-M01",
  "registration_status": "registered_pending_documents",
  "customer_name": "Rajesh Kumar",
  "policy_number": "POL-MOT-2026-9011",
  "category": "motor",
  "incident_date": "2026-10-12",
  "estimated_damage_amount": 45000.0,
  "created_at": "2026-11-21T08:24:15.123456Z",
  "required_documents": [
    "motor_policy",
    "claim_form",
    "vehicle_rc",
    "repair_estimate",
    "repair_invoice",
    "damage_photos"
  ],
  "message": "First Notice of Loss (FNOL) accepted. Unique Claim ID: CLM-2026-M01. Please upload supporting documentation."
}
```

### 3.2. List Claims
`GET /api/claims`
Supports filtering by `category`, `status`, and `search`. Returns list of claims with complexity tiers and ML anomaly outlier flags.

### 3.3. Get Claim Complexity Classification
`GET /api/claims/{claim_id}/complexity`
Returns transparent multi-factor complexity scoring:

**Response (200 OK):**
```json
{
  "claim_id": 1,
  "claim_number": "CLM-2026-M01",
  "complexity_level": "low",
  "complexity_score": 15,
  "reasons": [
    "Standard financial exposure: Declared loss of INR 43,500.00 qualifies for streamlined processing."
  ],
  "recommended_reviewer_tier": "Claims Operations Officer",
  "metrics": {
    "claim_amount": 43500.0,
    "document_count": 5,
    "inconsistency_count": 0,
    "high_severity_count": 0,
    "missing_document_count": 0,
    "third_party_involved": false,
    "policy_exclusions_triggered": false
  }
}
```

### 3.4. Get Hybrid Anomaly Analysis
`GET /api/claims/{claim_id}/anomaly`
Returns both rule-based discrepancies and scikit-learn Isolation Forest predictions:

**Response (200 OK):**
```json
{
  "claim_id": 3,
  "claim_number": "CLM-2026-M04",
  "rule_based_anomalies": [
    {
      "rule": "Duplicate Invoice Detected Across Claims",
      "finding_type": "duplicate_invoice",
      "severity": "high",
      "description": "Invoice number 'INV-2026-9012' was previously submitted in Claim #1. Potential recycled billing.",
      "evidence_sources": [
        {"document": "repair_invoice.pdf", "page": 1, "excerpt": "Invoice No: INV-2026-9012"}
      ]
    }
  ],
  "ml_anomaly_detection": {
    "is_anomaly": true,
    "anomaly_score": 0.825,
    "decision_score": -0.1302,
    "algorithm": "Isolation Forest (scikit-learn)",
    "contributing_features": [
      {
        "feature": "inconsistency_count",
        "value": 1.0,
        "expected_mean": 0.12,
        "z_score": 2.45,
        "interpretation": "Inconsistency Count is significantly higher than baseline distribution."
      }
    ],
    "limitations_disclaimer": "Isolation Forest identifies multidimensional mathematical outliers against historical distributions. An anomaly indicator signifies statistical atypicality requiring adjuster attention, and must never be construed as an accusation of fraud or automated denial."
  },
  "combined_assessment": "High Anomaly: Both deterministic rules (1 contradiction) and ML Isolation Forest indicate statistical and documentary atypicality.",
  "limitations_disclaimer": "Isolation Forest identifies multidimensional mathematical outliers against historical distributions..."
}
```

### 3.5. Get Evidence Traceability & Data Lineage
`GET /api/claims/{claim_id}/evidence-lineage`
Returns the complete graph from Claim ➔ Document ➔ Page ➔ Extracted Field ➔ Finding ➔ Risk Score ➔ Human Decision.

---

## 4. Multi-Agent Investigation & Finding Actions

### 4.1. Run 5-Agent Pipeline
`POST /api/claims/{claim_id}/investigate`
Executes the LangGraph StateGraph pipeline synchronously.

### 4.2. Accept, Dispute, or Resolve Finding
`PATCH /api/claims/{claim_id}/findings/{finding_id}`
Allows adjusters to record notes and dispute individual agent observations.

**Request Body:**
```json
{
  "action": "dispute",
  "comment": "Workshop surveyor verified invoice date corresponds to job card opening date."
}
```

---

## 5. Human Review & Adjudication

### 5.1. Record Adjudication Decision
`POST /api/claims/{claim_id}/review`
Authorizes an insurance officer's binding decision (`approved`, `rejected`, `request_info`, `escalate`).
