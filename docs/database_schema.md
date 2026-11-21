# ClaimGuard AI 2.0 – Database Schema Documentation

## 1. Relational Architecture Overview

ClaimGuard AI relies on a relational architecture powered by **SQLAlchemy ORM** and designed for high data integrity, strict auditability, and traceability across multi-agent executions. It is compatible with **PostgreSQL 16+** in production and **SQLite 3** for local development and integration tests.

### Key Database Design Principles:
- **Foreign Key Integrity**: Cascading relationships ensure that document deletions or claim updates maintain consistency.
- **Audit Immutability**: The `audit_logs` table records every state mutation with pre/post JSON snapshots.
- **Granular Finding Traceability**: Every discrepancy flagged by an agent is stored as an individual row in `agent_findings` referencing the originating `claim_id`, `agent_run_id`, severity, and source documents.

---

## 2. Entity-Relationship Diagram (ERD)

```mermaid
erDiagram
    users ||--o{ claims : "submits / manages"
    users ||--o{ review_decisions : "authorizes"
    users ||--o{ audit_logs : "triggers"
    
    claims ||--o{ policies : "associates"
    claims ||--o{ documents : "contains"
    claims ||--o{ agent_runs : "executes"
    claims ||--o{ agent_findings : "generates"
    claims ||--o| risk_assessments : "evaluates"
    claims ||--o| investigation_reports : "synthesizes"
    claims ||--o{ review_decisions : "concludes"
    claims ||--o{ audit_logs : "tracks"
    
    documents ||--o{ extracted_fields : "yields"
    agent_runs ||--o{ agent_findings : "records"

    users {
        int id PK
        string email UK
        string hashed_password
        string full_name
        string role
        boolean is_active
        datetime created_at
    }

    claims {
        int id PK
        string claim_number UK
        string category
        string status
        string policy_number
        string customer_name
        float estimated_damage_amount
        float claim_amount
        date incident_date
        string incident_time
        string incident_location
        string contact_email
        string contact_phone
        boolean third_party_involved
        json third_party_details
        string complexity_level
        json complexity_reasons
        float ml_anomaly_score
        boolean ml_is_anomaly
        json ml_anomaly_explanation
        datetime created_at
        datetime updated_at
        int created_by_id FK
    }

    policies {
        int id PK
        string policy_number UK
        string category
        string policyholder_name
        date start_date
        date expiry_date
        float coverage_limit
        float deductible
        json coverage_terms
        json exclusions
        string document_path
    }

    documents {
        int id PK
        int claim_id FK
        string original_filename
        string stored_filename
        string file_path
        string mime_type
        string document_type
        int file_size
        boolean is_ocr_applied
        datetime uploaded_at
    }

    extracted_fields {
        int id PK
        int document_id FK
        int claim_id FK
        string field_name
        string field_value
        float confidence
        int source_page
        string validation_status
        datetime created_at
    }

    agent_runs {
        int id PK
        int claim_id FK
        string agent_name
        string status
        json logs
        int execution_time_ms
        datetime start_time
        datetime end_time
    }

    agent_findings {
        int id PK
        int claim_id FK
        string agent_name
        string title
        string finding_type
        string field
        string expected_value
        string found_value
        string status
        string severity
        string explanation
        json evidence_docs
        boolean is_disputed
        string dispute_reason
        boolean is_resolved
        int resolved_by_id FK
        datetime created_at
    }

    risk_assessments {
        int id PK
        int claim_id FK
        float risk_score
        string risk_category
        json factor_breakdown
        string explanation
        datetime created_at
    }

    investigation_reports {
        int id PK
        int claim_id FK
        string executive_summary
        string policy_verdict
        string evidence_verdict
        string risk_verdict
        string recommended_action
        string complexity_level
        json complexity_reasons
        json anomaly_results
        json missing_documents
        json key_findings_summary
        datetime generated_at
    }

    review_decisions {
        int id PK
        int claim_id FK
        int reviewer_id FK
        string decision
        float approved_amount
        string notes
        json requested_items
        datetime created_at
    }

    audit_logs {
        int id PK
        int user_id FK
        int claim_id FK
        string action
        string entity_type
        string entity_id
        json details
        datetime timestamp
    }
```

---

## 3. Detailed Table Specifications

### 3.1. `claims` (with FNOL and Anomaly Attributes)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | PK, Auto-increment | Unique claim identifier |
| `claim_number` | String(100) | Unique, Not Null, Index | Business identifier (e.g., `CLM-2026-M01`) |
| `category` | String(50) | Not Null, Index | `motor` or `property` |
| `status` | String(50) | Not Null, Default: `submitted` | `submitted`, `extracting`, `investigating`, `review_required`, `approved_routine`, `escalated`, `closed` |
| `policy_number` | String(100) | Index | Associated insurance policy identifier |
| `customer_name` | String(255) | Not Null | Insured claimant name |
| `contact_email` | String(255) | Nullable | Claimant email |
| `contact_phone` | String(50) | Nullable | Claimant phone |
| `incident_date` | Date | Not Null | Date of accident/damage |
| `incident_time` | String(20) | Nullable | Time of incident (e.g. `14:30`) |
| `incident_location` | String(255) | Nullable | Geographical site of incident |
| `incident_description`| Text | Not Null | Reported narrative |
| `estimated_damage_amount`| Float | Nullable | Workshop/claimant estimated loss |
| `claim_amount` | Float | Not Null | Declared claimed loss amount |
| `third_party_involved`| Boolean | Default: False | Multi-party liability indicator |
| `third_party_details`| JSON | Default: `{}` | Third-party driver, vehicle, or phone |
| `complexity_level` | String(50) | Default: `low` | `low`, `medium`, `high` |
| `complexity_reasons`| JSON | Default: `[]` | List of complexity contributors |
| `ml_anomaly_score` | Float | Nullable | Isolation Forest anomaly score (0.0 - 1.0) |
| `ml_is_anomaly` | Boolean | Default: False | True if Isolation Forest flagged outlier |
| `ml_anomaly_explanation`| JSON | Default: `{}` | Outlier z-score breakdown and disclaimer |
| `created_by_id` | Integer | FK (`users.id`), Nullable | Submitting user ID |
| `created_at` | DateTime | Default: UTC Now | Ingestion timestamp |
| `updated_at` | DateTime | Default: UTC Now | Last modification timestamp |

### 3.2. `agent_findings` (with Finding Title and Dispute Actions)
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | PK, Auto-increment | Finding identifier |
| `claim_id` | Integer | FK (`claims.id`), Not Null | Associated claim ID |
| `agent_name` | String(100) | Not Null | Responsible agent name |
| `title` | String(200) | Nullable | Human-readable title of finding |
| `finding_type` | String(100) | Not Null | `date_mismatch`, `reg_mismatch`, `duplicate_invoice`, `amount_discrepancy`, `coverage_exclusion`, etc. |
| `field` | String(100) | Not Null | Target attribute |
| `expected_value` | Text | Nullable | Benchmark or expected value |
| `found_value` | Text | Nullable | Observed value across documents |
| `status` | String(50) | Not Null | `consistent`, `inconsistent`, `missing`, `flagged`, `verified` |
| `severity` | String(50) | Default: `low` | `low`, `medium`, `high` |
| `explanation` | Text | Not Null | Clear explanatory text |
| `evidence_docs` | JSON | Default: `[]` | List of `{document, page, field, excerpt}` |
| `is_disputed` | Boolean | Default: False | True if human officer disputed finding |
| `dispute_reason` | Text | Nullable | Adjuster dispute notes |
| `is_resolved` | Boolean | Default: False | True if finding marked resolved |
| `resolved_by_id` | Integer | FK (`users.id`), Nullable | Resolving adjuster |
| `created_at` | DateTime | Default: UTC Now | Finding creation timestamp |
