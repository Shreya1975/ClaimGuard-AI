# ClaimGuard AI – System Architecture Documentation

## 1. Executive Architecture Overview

**ClaimGuard AI** is an enterprise-grade, explainable multi-agent insurance claims investigation and risk assessment platform designed specifically for Property and Casualty (P&C) insurers. Built to address the challenges of manual claim processing, high-volume document reconciliation, and opaque automated decisioning, ClaimGuard AI provides a transparent, auditable, and human-in-the-loop investigation workflow.

### Core Architectural Tenets
1. **Explainable AI (XAI)**: No black-box decisions. Every risk score is computed through transparent, deterministic rules paired with generative rationale. Every finding is linked directly to source documents with page-level citations.
2. **Human-in-the-Loop (HITL) Governance**: In compliance with insurance regulatory standards, the AI system **never** makes binding claim approvals or denials. It serves strictly as an intelligent assistant, compiling an investigation dossier for authorized insurance officers.
3. **Multi-Agent Specialization**: Rather than relying on a single monolithic prompt, five specialized agents coordinate through a typed **LangGraph StateGraph**, achieving separation of concerns, parallel processing, and isolated failure domains.
4. **Resilient Dual-Mode Execution**: Built for real-world enterprise environments, all pipeline modules support graceful degradation—including OCR fallback for scanned imagery, and BM25 semantic chunk retrieval when neural vector stores are loading.

---

## 2. Multi-Agent Topology & LangGraph Orchestration

ClaimGuard AI orchestrates five specialized agents using **LangGraph** (`langgraph.graph.StateGraph`). The workflow executes sequentially and concurrently through a shared state container:

```mermaid
flowchart TD
    Start([Claim Submitted]) --> A1[Agent 1: Document Extraction Agent]
    A1 --> CheckDocs{Documents Extracted?}
    CheckDocs -- Yes --> ParallelFork((Parallel Fork))
    CheckDocs -- Failed --> ErrorNode[Log Error & Request Review]
    
    ParallelFork --> A2[Agent 2: Policy Validation Agent\n(RAG Retrieval & Clause Analysis)]
    ParallelFork --> A3[Agent 3: Evidence Verification Agent\n(Cross-Doc Inconsistency & Duplicates)]
    
    A2 --> ParallelJoin((Parallel Join))
    A3 --> ParallelJoin
    
    ParallelJoin --> A4[Agent 4: Risk Assessment Agent\n(Deterministic 0-100 Scoring)]
    A4 --> A5[Agent 5: Investigation Report Agent\n(Synthesis & Recommendations)]
    A5 --> Router{Risk Tier or Inconsistencies?}
    
    Router -- High Risk / Discrepancies --> HITLPause[Human-in-the-Loop Pause\nClaim Status: review_required]
    Router -- Low Risk / Consistent --> HITLPass[Human Review Queue\nClaim Status: review_required]
    
    HITLPause --> HumanDecision[Claims Officer Review & Adjudication]
    HITLPass --> HumanDecision
    HumanDecision --> FinalState([Claim Closed / Settled / Escalated])
```

### Shared State Schema (`ClaimInvestigationState`)
The agents communicate through a typed Python dictionary defining the state payload:

```python
class ClaimInvestigationState(TypedDict):
    claim_id: int
    claim_number: str
    category: str  # "motor" or "property"
    status: str
    document_ids: List[int]
    documents: List[Dict[str, Any]]
    extracted_data: Dict[str, Any]
    policy_clauses: List[Dict[str, Any]]
    policy_validation: Dict[str, Any]
    verification_findings: List[Dict[str, Any]]
    missing_documents: List[str]
    risk_assessment: Dict[str, Any]
    investigation_report: Dict[str, Any]
    errors: List[str]
    iteration_count: int
```

---

## 3. Deep Dive: The 5 Specialized Agents

### Agent 1: Document Extraction Agent
- **Purpose**: Ingests multi-format uploaded files (PDFs, TIFFs, PNGs), classifies their insurance document type, extracts text with OCR fallback, and captures structured business entities.
- **Workflow**:
  1. Inspects the document byte-stream using **PyMuPDF (`fitz`)**.
  2. If the page contains non-selectable bitmap content, triggers **Tesseract OCR (`pytesseract`)** with adaptive binarization via Pillow.
  3. Classifies document into domain manifests:
     - **Motor**: `motor_policy`, `claim_form`, `vehicle_rc`, `accident_report`, `repair_estimate`, `repair_invoice`, `damage_photos`.
     - **Property**: `property_policy`, `claim_form`, `ownership_proof`, `incident_report`, `repair_estimate`, `repair_invoice`, `damage_photos`.
  4. Executes high-precision regex structured extraction for critical entities (dates, registration numbers, invoice totals, policy numbers).
  5. Leverages **Gemini LLM** structured output (`gemini-1.5-flash` or `gemini-1.5-pro`) for unstructured narrative fields (incident descriptions, damage details).
  6. Persists extracted key-value pairs into PostgreSQL `extracted_fields` table with confidence scores and source page tracking.

### Agent 2: Policy Validation Agent (RAG-Powered)
- **Purpose**: Verifies that the claimed incident falls within the legal policy term, matches insured assets/entities, identifies applicable deductibles, and retrieves exclusionary clauses.
- **RAG Subsystem**:
  - Chunks policy documents into semantic sections (500–1000 characters with 100-character overlap) preserving `page_number`, `clause_title`, and `document_id` metadata.
  - Generates dense vector embeddings using `all-MiniLM-L6-v2` stored in **FAISS**.
  - BM25 keyword-semantic hybrid scoring ensures zero-hallucination clause retrieval.
- **Verifications**:
  - Temporal validity: Checks if `incident_date` lies strictly between `policy_start_date` and `policy_expiry_date`.
  - Exclusions check: Semantic query against policy for specific incident perils (e.g., *Flood / Water logging* exclusion under special endorsements, *Drunk driving*, *Unlicensed driver*).
  - Limit & Deductible identification: Retrieves maximum coverage caps and compulsory deductibles.

### Agent 3: Cross-Document Evidence Verification Agent
- **Purpose**: Cross-examines extracted data across all uploaded documents to detect discrepancies, missing mandatory forms, or duplicate submissions.
- **Verification Logic**:
  - **Motor Verification**:
    - Compares `vehicle_registration` across Claim Form, RC, Repair Estimate, and Repair Invoice.
    - Reconciles `accident_date` across Claim Form, Police FIR, and Repair Estimate.
    - Evaluates repair cost inflation: flags claims where `invoice_amount` exceeds `estimate_amount` by >20%.
  - **Property Verification**:
    - Normalizes and token-matches `property_address` across Ownership Deed, Claim Form, and Repair Invoice.
    - Verifies `incident_date` across Fire/Incident Report and Claim Form.
    - Evaluates replacement cost variance.
  - **Global Fraud Indicator (Duplicate Invoices)**:
    - Queries the database `documents` and `extracted_fields` across *all historic claims* to identify if the current invoice number has previously been submitted for another policyholder.

### Agent 4: Explainable Risk Assessment Agent
- **Purpose**: Aggregates findings from Agents 2 and 3 into an auditable 0–100 risk score with explicit point deductions and category weighting.
- **Scoring Breakdown Matrix**:
  | Risk Factor | Point Weight | Evaluation Metric |
  | :--- | :---: | :--- |
  | **Policy Invalidation** | 25 pts | Incident date outside active policy term |
  | **Major Identifier Inconsistency** | 20 pts | Mismatch in Vehicle Reg or Property Address |
  | **Duplicate Invoice Detected** | 20 pts | Invoice identifier appears in historic database claims |
  | **Accident Date Discrepancy** | 15 pts | Discrepancy > 1 day between Claim Form and Repair Docs |
  | **Cost Surge > 20%** | 15 pts | Invoice exceeds estimate by >20% without explanation |
  | **Missing Critical Document** | 10 pts | Absence of mandatory proof (e.g., RC, Ownership deed) |
  | **Exclusionary Peril Trigger** | 15 pts | Incident description matches policy exclusion clause |
- **Score Normalization & Tiering**:
  - **Low Risk (0 – 29)**: Standard routine claim. No structural discrepancies.
  - **Medium Risk (30 – 59)**: Moderate discrepancy (e.g., missing supplementary photo or minor date variance). Needs document clarification.
  - **High Risk (60 – 100)**: Multiple contradictions, expired policy, or duplicate invoice. Prioritized for Special Investigation Unit (SIU).

### Agent 5: Investigation Report Agent
- **Purpose**: Compiles a comprehensive, professional claim dossier that bridges technical agent findings into clear insurance terminology for claims officers.
- **Outputs**:
  - Executive Claim Summary.
  - Coverage & Policy Adjudication Summary (with citations).
  - Evidence Discrepancy Matrix (Claim Form vs. Repair Invoice vs. Police Report).
  - Explainable Risk Score breakdown.
  - Recommended Next Action:
    - `routine_review`: Standard fast-track processing.
    - `request_documents`: Request missing proof or photo clarification.
    - `verify_conflicts`: Dispatch surveyor to verify specific discrepancies.
    - `escalate_investigation`: Refer file to SIU (Special Investigation Unit) for fraud investigation.

---

## 4. End-to-End Data Flow

```mermaid
sequenceDiagram
    autonumber
    actor Officer as Insurance Claims Officer
    participant UI as React Frontend
    participant API as FastAPI Gateway
    participant DB as PostgreSQL Database
    participant Orchestrator as LangGraph Pipeline
    participant RAG as FAISS Vector Engine
    participant LLM as Google Gemini API

    Officer->>UI: Uploads claim documents (PDF/Images)
    UI->>API: POST /api/claims/{id}/documents (Multipart)
    API->>DB: Store Document metadata & file path
    Officer->>UI: Clicks "Run Investigation"
    UI->>API: POST /api/investigation/{id}/run
    API->>Orchestrator: Initialize ClaimInvestigationState

    rect rgb(240, 248, 255)
        Note over Orchestrator: Agent 1: Document Extraction
        Orchestrator->>DB: Fetch Claim Documents
        Orchestrator->>Orchestrator: PyMuPDF + Tesseract OCR
        Orchestrator->>LLM: Extract unstructured fields
        Orchestrator->>DB: Persist extracted_fields
    end

    rect rgb(245, 255, 245)
        Note over Orchestrator: Agent 2 & Agent 3 (Parallel Execution)
        par Policy Validation (Agent 2)
            Orchestrator->>RAG: Query policy clauses & exclusions
            RAG-->>Orchestrator: Top chunks with page citations
            Orchestrator->>DB: Persist Policy Findings
        and Evidence Verification (Agent 3)
            Orchestrator->>DB: Query for cross-claim duplicate invoices
            Orchestrator->>Orchestrator: Compare identifiers, dates, and amounts
            Orchestrator->>DB: Persist AgentFindings (inconsistencies)
        end
    end

    rect rgb(255, 250, 240)
        Note over Orchestrator: Agent 4: Risk Assessment
        Orchestrator->>Orchestrator: Calculate weighted 0-100 score
        Orchestrator->>DB: Save RiskAssessment record
    end

    rect rgb(255, 245, 245)
        Note over Orchestrator: Agent 5: Investigation Dossier
        Orchestrator->>LLM: Generate executive synthesis & recommendations
        Orchestrator->>DB: Save InvestigationReport & Update Claim status
    end

    Orchestrator-->>API: Investigation Complete
    API-->>UI: Return 200 OK (Investigation State)
    UI-->>Officer: Render interactive dashboard with findings, citations, and risk gauge
    Officer->>UI: Submits Final Decision (Approve / Reject / Request Docs)
    UI->>API: POST /api/review/{id}/decision
    API->>DB: Persist ReviewDecision & AuditLog
```

---

## 5. Security, Privacy & Compliance Architecture

1. **Authentication & Access Control**:
   - Industry-standard **OAuth2 with JWT (JSON Web Tokens)** using HS256 encryption.
   - Granular **Role-Based Access Control (RBAC)**:
     - `officer`: Upload claims, review dossiers, approve routine claims.
     - `investigator`: Full access to SIU escalation flags, fraud pattern analysis, and deep cross-matching.
     - `admin`: User provisioning, policy configuration, audit log inspection.
2. **Document Isolation**:
   - Secure server-side disk storage with unique UUID file naming to prevent directory traversal attacks.
   - PII protection: Extraction pipeline masks sensitive identifiers in audit trails.
3. **Immutable Audit Trails**:
   - Every agent execution, document ingestion, and human decision creates an unalterable row in the `audit_logs` table recording timestamp, user ID, client IP, action name, and structured JSON diff.
4. **Regulatory Transparency (Insurance Compliance)**:
   - Complies with insurance disclosure laws requiring policyholders to receive specific clause citations when coverage is denied or restricted.
