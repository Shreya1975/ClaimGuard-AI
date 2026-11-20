# ClaimGuard AI – REST API Documentation

## 1. Overview & Authentication

ClaimGuard AI exposes a comprehensive RESTful API built on **FastAPI**. All endpoints are versioned under `/api/` and return standard JSON payloads.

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

**Request Body:**
```json
{
  "email": "analyst@claimguard.ai",
  "password": "SecurePassword123!",
  "full_name": "Jane Analyst",
  "role": "officer"
}
```

**Response (201 Created):**
```json
{
  "id": 4,
  "email": "analyst@claimguard.ai",
  "full_name": "Jane Analyst",
  "role": "officer",
  "is_active": true,
  "created_at": "2026-11-20T10:00:00Z"
}
```

### 2.2. Login
`POST /api/auth/login`
Authenticates user credentials and returns a JWT access token.

**Request Body (`application/x-www-form-urlencoded` or JSON):**
```json
{
  "username": "officer@claimguard.ai",
  "password": "Officer@123"
}
```

**Response (200 OK):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "email": "officer@claimguard.ai",
    "full_name": "Claims Officer",
    "role": "officer"
  }
}
```

### 2.3. Current User Profile
`GET /api/auth/me`
Retrieves profile and role for the authenticated user.

---

## 3. Claims Management Endpoints

### 3.1. List Claims
`GET /api/claims`

**Query Parameters:**
- `category` (optional, string): Filter by `motor` or `property`.
- `status` (optional, string): Filter by `submitted`, `review_required`, `approved`, `rejected`, etc.
- `search` (optional, string): Search by claim number, customer name, or policy number.
- `skip` (optional, int, default: 0): Pagination offset.
- `limit` (optional, int, default: 50): Number of records.

**Response (200 OK):**
```json
[
  {
    "id": 1,
    "claim_number": "CLM-2026-M01",
    "category": "motor",
    "status": "review_required",
    "policy_number": "POL-MOT-2026-7891",
    "customer_name": "Rahul Sharma",
    "estimated_amount": 45000.0,
    "claimed_amount": 43500.0,
    "incident_date": "2026-10-12",
    "created_at": "2026-11-20T10:30:00Z",
    "risk_score": 15.0,
    "risk_category": "low"
  }
]
```

### 3.2. Create Claim
`POST /api/claims`

**Request Body:**
```json
{
  "claim_number": "CLM-2026-M11",
  "category": "motor",
  "customer_name": "Priya Nair",
  "policy_number": "POL-MOT-2026-9921",
  "incident_date": "2026-11-05",
  "estimated_amount": 62000.0,
  "description": "Rear bumper collision during parking"
}
```

### 3.3. Get Claim Details
`GET /api/claims/{id}`
Returns complete claim dossier including documents, assigned officer, risk assessment, and review history.

---

## 4. Document Ingestion Endpoints

### 4.1. Upload Document
`POST /api/claims/{id}/documents`
Accepts multipart file upload and triggers classification and OCR pipeline.

**Request:** `multipart/form-data`
- `file`: Binary file (PDF, PNG, JPG).
- `document_type`: (Optional) Explicit type or `auto_detect`.

**Response (201 Created):**
```json
{
  "id": 12,
  "claim_id": 1,
  "filename": "repair_invoice_20261120.pdf",
  "original_name": "Repair_Invoice.pdf",
  "document_type": "repair_invoice",
  "page_count": 1,
  "is_scanned": false,
  "ocr_processed": false,
  "uploaded_at": "2026-11-20T10:35:00Z"
}
```

### 4.2. Get Document Extracted Fields
`GET /api/documents/{id}/fields`
Returns all structured key-value pairs extracted from a document.

**Response (200 OK):**
```json
[
  {
    "id": 45,
    "field_name": "invoice_number",
    "field_value": "INV-2026-9012",
    "confidence": 0.98,
    "page_number": 1,
    "extraction_method": "regex"
  },
  {
    "id": 46,
    "field_name": "invoice_amount",
    "field_value": "43500.0",
    "confidence": 0.96,
    "page_number": 1,
    "extraction_method": "regex"
  }
]
```

---

## 5. Investigation & Multi-Agent Execution

### 5.1. Execute Full Investigation Pipeline
`POST /api/investigation/{id}/run`
Triggers the 5-agent LangGraph StateGraph pipeline synchronously or asynchronously.

**Response (200 OK):**
```json
{
  "status": "completed",
  "claim_id": 1,
  "execution_time_seconds": 3.42,
  "agents_executed": [
    "document_extraction_agent",
    "policy_validation_agent",
    "evidence_verification_agent",
    "risk_assessment_agent",
    "investigation_report_agent"
  ],
  "risk_score": 15.0,
  "risk_category": "low",
  "recommended_action": "routine_review"
}
```

### 5.2. Get Discrepancy Findings
`GET /api/investigation/{id}/findings`
Returns all discrete findings flagged by the agents.

**Response (200 OK):**
```json
[
  {
    "id": 8,
    "agent_name": "evidence_verification_agent",
    "finding_type": "inconsistency",
    "severity": "medium",
    "field_affected": "accident_date",
    "description": "Accident date differs between Claim Form (2026-10-12) and Repair Estimate (2026-10-15).",
    "evidence_sources": {
      "claim_form.pdf": "2026-10-12 (page 1)",
      "repair_estimate.pdf": "2026-10-15 (page 1)"
    }
  }
]
```

### 5.3. Get Explainable Risk Score
`GET /api/investigation/{id}/risk`
Returns the transparent 0–100 risk score breakdown with contributing weights.

**Response (200 OK):**
```json
{
  "risk_score": 75.0,
  "risk_category": "high",
  "factor_breakdown": {
    "policy_validity": 0.0,
    "duplicate_invoice": 20.0,
    "identifier_inconsistency": 20.0,
    "accident_date_discrepancy": 15.0,
    "repair_cost_surge": 15.0,
    "missing_documents": 5.0
  },
  "top_concerns": [
    "Duplicate invoice identifier INV-2026-9012 submitted in another claim.",
    "Vehicle registration MH28AB1234 does not match RC plate MH12DE5678."
  ],
  "reasoning": "High fraud probability detected due to duplicate billing records and conflicting vehicle registration numbers."
}
```

### 5.4. Get Investigation Report Dossier
`GET /api/investigation/{id}/report`
Returns the full synthesized investigation dossier generated by Agent 5.

---

## 6. Human Review & Adjudication Endpoints

### 6.1. Submit Human Adjudication Decision
`POST /api/review/{id}/decision`
Authorizes an insurance officer's binding decision. Updates claim status and records immutable audit log.

**Request Body:**
```json
{
  "decision": "approved",
  "approved_amount": 43500.0,
  "notes": "Verified accident details with workshop surveyor. Repairs align with policy coverage terms.",
  "stipulations": [
    "Salvage handover of replaced bumper to designated insurer depot"
  ]
}
```

**Response (200 OK):**
```json
{
  "id": 3,
  "claim_id": 1,
  "decision": "approved",
  "approved_amount": 43500.0,
  "reviewer_name": "Claims Officer",
  "decided_at": "2026-11-20T11:15:00Z"
}
```

---

## 7. Dashboard & Audit Trail Endpoints

### 7.1. Get Dashboard Analytics
`GET /api/dashboard/stats`
Returns aggregate operational metrics for claims portfolio.

**Response (200 OK):**
```json
{
  "total_claims": 24,
  "pending_review": 6,
  "approved_claims": 14,
  "escalated_claims": 4,
  "average_risk_score": 38.5,
  "risk_distribution": {
    "low": 12,
    "medium": 8,
    "high": 4
  },
  "category_breakdown": {
    "motor": 14,
    "property": 10
  }
}
```

### 7.2. Query Audit Log Ledger
`GET /api/audit/logs`
Returns chronologically ordered audit logs with optional filters for user, claim, or action type.

---

## 8. HTTP Status Codes & Error Handling

All error responses adhere to standard HTTP status codes:
| Code | Meaning | Example Scenario |
| :--- | :--- | :--- |
| `200 OK` | Request succeeded | Document details or report returned |
| `201 Created` | Resource created | Claim submitted or document uploaded |
| `400 Bad Request` | Invalid payload | Missing required fields or unparseable JSON |
| `401 Unauthorized` | Missing / Invalid Token | Expired or absent Bearer JWT |
| `403 Forbidden` | Insufficient Permissions| Officer attempting admin-only configuration |
| `404 Not Found` | Entity missing | Claim ID or Document ID does not exist |
| `422 Unprocessable` | Schema validation error | Malformed email address or negative invoice amount |
| `500 Server Error` | Pipeline failure | OCR timeout or database connection failure |
