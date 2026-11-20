# ClaimGuard AI – Database Schema Documentation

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
        float estimated_amount
        float claimed_amount
        date incident_date
        datetime created_at
        datetime updated_at
        int assigned_officer_id FK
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
        string filename
        string file_path
        string file_type
        string document_type
        int page_count
        boolean is_scanned
        boolean ocr_processed
        datetime uploaded_at
    }

    extracted_fields {
        int id PK
        int document_id FK
        string field_name
        string field_value
        string data_type
        float confidence
        int page_number
        string extraction_method
        datetime extracted_at
    }

    agent_runs {
        int id PK
        int claim_id FK
        string agent_name
        string status
        json input_summary
        json output_summary
        int execution_time_ms
        datetime started_at
        datetime completed_at
    }

    agent_findings {
        int id PK
        int claim_id FK
        int agent_run_id FK
        string agent_name
        string finding_type
        string severity
        string field_affected
        string description
        json evidence_sources
        datetime created_at
    }

    risk_assessments {
        int id PK
        int claim_id FK
        float risk_score
        string risk_category
        json factor_breakdown
        json top_concerns
        string reasoning
        datetime evaluated_at
    }

    investigation_reports {
        int id PK
        int claim_id FK
        string executive_summary
        json policy_summary
        json evidence_summary
        json discrepancies
        string recommended_action
        string reasoning
        json evidence_matrix
        datetime generated_at
    }

    review_decisions {
        int id PK
        int claim_id FK
        int reviewer_id FK
        string decision
        float approved_amount
        string notes
        json stipulations
        datetime decided_at
    }

    audit_logs {
        int id PK
        int user_id FK
        int claim_id FK
        string action
        string entity_type
        int entity_id
        json details
        string ip_address
        datetime timestamp
    }
```

---

## 3. Detailed Table Specifications

### 3.1. `users`
Stores user credentials, role assignments, and account statuses.
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | PK, Auto-increment | Unique user identifier |
| `email` | String(255) | Unique, Not Null, Index | User login email |
| `hashed_password` | String(255) | Not Null | Bcrypt hashed credential |
| `full_name` | String(255) | Not Null | Full display name |
| `role` | String(50) | Not Null | `officer`, `investigator`, `admin` |
| `is_active` | Boolean | Default: True | Account activation state |
| `created_at` | DateTime | Default: UTC Now | Account creation timestamp |

### 3.2. `claims`
The core entity tracking insurance claims throughout their lifecycle.
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | PK, Auto-increment | Unique claim identifier |
| `claim_number` | String(50) | Unique, Not Null, Index | Business identifier (e.g., `CLM-2026-M01`) |
| `category` | String(50) | Not Null, Index | `motor` or `property` |
| `status` | String(50) | Not Null, Default: `submitted` | `submitted`, `documents_uploaded`, `investigating`, `review_required`, `approved`, `rejected`, `info_requested` |
| `policy_number` | String(100) | Index | Associated insurance policy identifier |
| `customer_name` | String(255) | Not Null | Insured claimant name |
| `estimated_amount`| Float | Nullable | Initial claimed or estimated cost |
| `claimed_amount` | Float | Nullable | Final invoice or claimed amount |
| `incident_date` | Date | Nullable | Date when the accident/damage occurred |
| `assigned_officer_id`| Integer | FK (`users.id`), Nullable | Assigned reviewing officer |
| `created_at` | DateTime | Default: UTC Now | Submission timestamp |
| `updated_at` | DateTime | Default: UTC Now | Last modification timestamp |

### 3.3. `policies`
Repository of insurance policies containing coverage rules and RAG source files.
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | PK, Auto-increment | Unique policy ID |
| `policy_number` | String(100) | Unique, Not Null, Index | Legal policy schedule number |
| `category` | String(50) | Not Null | `motor` or `property` |
| `policyholder_name`| String(255) | Not Null | Insured individual/entity |
| `start_date` | Date | Not Null | Policy inception date |
| `expiry_date` | Date | Not Null | Policy expiration date |
| `coverage_limit` | Float | Not Null | Maximum insured indemnity amount |
| `deductible` | Float | Default: 0.0 | Standard deductible |
| `coverage_terms` | JSON | Nullable | Covered perils and clauses |
| `exclusions` | JSON | Nullable | Specific non-covered endorsements |
| `document_path` | String(500) | Nullable | Path to policy PDF document for RAG |

### 3.4. `documents`
Stores metadata and file locations for all uploaded claim documentation.
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | PK, Auto-increment | Unique document ID |
| `claim_id` | Integer | FK (`claims.id`), Not Null | Associated claim ID |
| `filename` | String(255) | Not Null | Stored unique filename |
| `original_name` | String(255) | Not Null | Client original upload name |
| `file_path` | String(500) | Not Null | Filesystem path on storage disk |
| `file_type` | String(50) | Not Null | MIME type (`application/pdf`, etc.) |
| `document_type` | String(100) | Not Null, Index | Classified category (e.g. `repair_invoice`) |
| `page_count` | Integer | Default: 1 | Number of pages |
| `is_scanned` | Boolean | Default: False | True if document required OCR |
| `ocr_processed` | Boolean | Default: False | True if OCR extraction completed |
| `uploaded_at` | DateTime | Default: UTC Now | Ingestion timestamp |

### 3.5. `extracted_fields`
Atomic key-value pairs extracted from documents with confidence and source page references.
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | PK, Auto-increment | Extracted field ID |
| `document_id` | Integer | FK (`documents.id`), Not Null | Source document |
| `field_name` | String(100) | Not Null, Index | Normalized name (e.g. `vehicle_registration`) |
| `field_value` | String(1000)| Nullable | Extracted textual or numeric value |
| `data_type` | String(50) | Default: `string` | `string`, `date`, `currency`, `number` |
| `confidence` | Float | Default: 1.0 | Extraction confidence score (0.0 - 1.0) |
| `page_number` | Integer | Default: 1 | Source page in document |
| `extraction_method`| String(50)| Default: `regex` | `regex`, `ocr_regex`, `llm_structured` |
| `extracted_at` | DateTime | Default: UTC Now | Extraction timestamp |

### 3.6. `agent_runs`
Telemetry log for multi-agent execution steps within the LangGraph StateGraph.
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | PK, Auto-increment | Run telemetry ID |
| `claim_id` | Integer | FK (`claims.id`), Not Null | Associated claim ID |
| `agent_name` | String(100) | Not Null, Index | Identifying agent name |
| `status` | String(50) | Not Null | `running`, `completed`, `failed` |
| `input_summary` | JSON | Nullable | Input arguments and state snapshot |
| `output_summary` | JSON | Nullable | Output state modifications |
| `execution_time_ms`| Integer | Nullable | Latency duration in milliseconds |
| `started_at` | DateTime | Default: UTC Now | Execution start timestamp |
| `completed_at` | DateTime | Nullable | Execution end timestamp |

### 3.7. `agent_findings`
Discrete observations, policy contradictions, and cross-document inconsistencies.
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | PK, Auto-increment | Finding ID |
| `claim_id` | Integer | FK (`claims.id`), Not Null | Associated claim ID |
| `agent_run_id` | Integer | FK (`agent_runs.id`), Nullable | Generating agent run |
| `agent_name` | String(100) | Not Null | Source agent |
| `finding_type` | String(50) | Not Null | `inconsistency`, `exclusion`, `duplicate`, `missing` |
| `severity` | String(50) | Not Null | `low`, `medium`, `high`, `critical` |
| `field_affected` | String(100) | Nullable | Target attribute (e.g., `accident_date`) |
| `description` | String(1000)| Not Null | Human-readable explanation of discrepancy |
| `evidence_sources`| JSON | Nullable | Document names, pages, and conflicting values |
| `created_at` | DateTime | Default: UTC Now | Finding creation timestamp |

### 3.8. `risk_assessments`
Final quantitative risk evaluation generated by Agent 4.
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | PK, Auto-increment | Risk assessment ID |
| `claim_id` | Integer | FK (`claims.id`), Unique, Not Null | Associated claim |
| `risk_score` | Float | Not Null | Overall normalized score (0.0 to 100.0) |
| `risk_category` | String(50) | Not Null | `low`, `medium`, `high` |
| `factor_breakdown`| JSON | Not Null | Detailed point contribution per rule |
| `top_concerns` | JSON | Nullable | List of primary risk drivers |
| `reasoning` | String(2000)| Not Null | Natural language risk explanation |
| `evaluated_at` | DateTime | Default: UTC Now | Evaluation timestamp |

### 3.9. `investigation_reports`
Comprehensive synthesis compiled by Agent 5 for claims officers.
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | PK, Auto-increment | Report ID |
| `claim_id` | Integer | FK (`claims.id`), Unique, Not Null | Associated claim |
| `executive_summary`| String(4000)| Not Null | High-level claims briefing |
| `policy_summary` | JSON | Nullable | Policy period, limits, and deductible findings |
| `evidence_summary` | JSON | Nullable | Verification metrics across documents |
| `discrepancies` | JSON | Nullable | Detailed conflicting evidence matrix |
| `recommended_action`| String(100)| Not Null | `routine_review`, `request_documents`, `verify_conflicts`, `escalate_investigation` |
| `reasoning` | String(2000)| Not Null | Explanation supporting the recommendation |
| `evidence_matrix` | JSON | Nullable | Cross-document field values side-by-side |
| `generated_at` | DateTime | Default: UTC Now | Generation timestamp |

### 3.10. `review_decisions`
The authoritative human adjudicator's decision.
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | PK, Auto-increment | Decision ID |
| `claim_id` | Integer | FK (`claims.id`), Not Null | Associated claim |
| `reviewer_id` | Integer | FK (`users.id`), Not Null | Authorized claims officer |
| `decision` | String(50) | Not Null | `approved`, `rejected`, `info_requested`, `escalated` |
| `approved_amount` | Float | Nullable | Final payable settlement amount |
| `notes` | String(2000)| Not Null | Officer rationale and audit comments |
| `stipulations` | JSON | Nullable | Pre-settlement conditions or salvage requirements |
| `decided_at` | DateTime | Default: UTC Now | Decision timestamp |

### 3.11. `audit_logs`
Tamper-evident system activity ledger for compliance and forensics.
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | Integer | PK, Auto-increment | Audit log entry ID |
| `user_id` | Integer | FK (`users.id`), Nullable | Performing user (null for system triggers) |
| `claim_id` | Integer | FK (`claims.id`), Nullable | Subject claim |
| `action` | String(100) | Not Null, Index | e.g., `INVESTIGATION_TRIGGERED`, `CLAIM_APPROVED` |
| `entity_type` | String(50) | Not Null | Target table entity name |
| `entity_id` | Integer | Nullable | Target row ID |
| `details` | JSON | Nullable | State diff or contextual payload |
| `ip_address` | String(50) | Nullable | Client IP address |
| `timestamp` | DateTime | Default: UTC Now, Index | Event timestamp |
