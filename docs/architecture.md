# ClaimGuard AI 2.0 – System Architecture Documentation

## 1. Executive Architecture Overview

**ClaimGuard AI 2.0** is an evidence-driven multi-agent FNOL processing, anomaly detection, and insurance claims intelligence platform designed specifically for Property and Casualty (P&C) insurers. Built as an advanced software engineering demonstration and technical interview defense for **ValueMomentum**, it provides an end-to-end, explainable, and fully auditable investigation workflow.

### Core Architectural Tenets:
1. **Intelligent FNOL Intake**: Rapid First Notice of Loss registration with customer contact details, incident telemetry, financial damage exposure, and multi-party liability indicators.
2. **Explainable AI (XAI)**: No black-box decisions. Risk scores are deconstructed into an itemized point ledger. Every observation cites the exact source document and page number.
3. **Hybrid Anomaly Detection**: Combines deterministic domain rules (duplicate invoice detection, plate/address reconciliation, repair cost surge) with **scikit-learn Isolation Forest** multivariate statistical outlier analysis.
4. **Claim Complexity Classification**: Multi-factor classification categorizing claims into Low, Medium, and High complexity tiers to automate supervisory routing.
5. **End-to-End Evidence Lineage**: Clear graph linkage from Claim ➔ Uploaded Document ➔ Page Citation ➔ Extracted Entity ➔ Agent Finding ➔ Risk/Anomaly Assessment ➔ Authorized Human Adjudication.
6. **Strict Human-in-the-Loop (HITL) Governance**: In compliance with insurance regulatory standards, the AI system **never** makes binding claim approvals or denials. It serves strictly as an intelligent assistant for authorized insurance officers.

---

## 2. Multi-Agent Topology & LangGraph Orchestration

ClaimGuard AI orchestrates five specialized agents using **LangGraph** (`langgraph.graph.StateGraph`) executing sequentially and concurrently through a shared state container:

```mermaid
flowchart TD
    Start([FNOL Claim Submitted]) --> A1[Agent 1: Document Extraction Agent\n(PyMuPDF + Tesseract OCR + LLM)]
    A1 --> CheckDocs{Documents Extracted?}
    CheckDocs -- Yes --> ParallelFork((Parallel Fork))
    CheckDocs -- Failed --> ErrorNode[Log Error & Request Review]
    
    ParallelFork --> A2[Agent 2: Policy Validation Agent\n(RAG Retrieval & Clause Analysis)]
    ParallelFork --> A3[Agent 3: Evidence Verification Agent\n(Cross-Doc Inconsistency & Duplicates)]
    
    A2 --> ParallelJoin((Parallel Join))
    A3 --> ParallelJoin
    
    ParallelJoin --> MLNode[Hybrid Anomaly & Complexity Engine\n(Isolation Forest + Complexity Rules)]
    MLNode --> A4[Agent 4: Risk Assessment Agent\n(Deterministic 0-100 Scoring)]
    A4 --> A5[Agent 5: Investigation Report Agent\n(Synthesis & Recommendations)]
    A5 --> Router{Risk Tier or Inconsistencies?}
    
    Router -- High / Medium Risk --> HITLPause[Human-in-the-Loop Pause\nClaim Status: review_required]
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
    category: str  # "motor" or "property"
    customer_name: str
    claim_number: str
    claim_amount: float
    estimated_damage_amount: float
    incident_date: str
    incident_description: str
    third_party_involved: bool
    
    # Ingested and classified document data
    extracted_by_doc: Dict[str, Dict[str, Any]]
    
    # Agent findings collected across nodes
    policy_findings: Annotated[List[Dict[str, Any]], operator.add]
    evidence_findings: Annotated[List[Dict[str, Any]], operator.add]
    missing_documents: List[str]
    is_duplicate_invoice: bool
    
    # RAG clauses
    retrieved_clauses: List[Dict[str, Any]]
    
    # Anomaly Detection & Complexity
    ml_anomaly_result: Dict[str, Any]
    complexity_level: str
    complexity_reasons: List[str]
    
    # Risk assessment outputs
    risk_score: float
    risk_category: str
    factor_breakdown: List[Dict[str, Any]]
    risk_explanation: str
    
    # Final Investigation Report
    investigation_report: Optional[Dict[str, Any]]
    status: str
    requires_human_review: bool
    human_decision: Optional[str]
    error: Optional[str]
```

---

## 3. The Five Specialized AI Agents

### Agent 1: Document Extraction Agent
- **File**: `backend/app/agents/document_agent.py`
- Ingests uploaded PDFs and images (TIFF, PNG, JPG).
- Extracts raw text using **PyMuPDF (`fitz`)**; triggers **Tesseract OCR** with adaptive binarization for scanned pages.
- Classifies documents into domain categories (`motor_policy`, `claim_form`, `vehicle_rc`, `repair_estimate`, `repair_invoice`, `police_fir`, etc.).
- Executes high-precision regex extraction for dates, registration numbers, invoice totals, and policy IDs.
- Leverages **Gemini LLM** structured output for unstructured damage descriptions.
- Persists extracted key-value pairs into `extracted_fields` with confidence scores and source page numbers.

### Agent 2: Policy Validation Agent (RAG-Powered)
- **File**: `backend/app/agents/policy_agent.py`
- Chunks policy schedules (600 characters with 100-character overlap) preserving `page_number` and clause titles.
- Generates dense vector embeddings using `all-MiniLM-L6-v2` stored in **FAISS**, combined with BM25 keyword-semantic ranking.
- Checks whether `incident_date` lies strictly within `policy_start_date` and `policy_expiry_date`.
- Retrieves applicable coverage limits, deductibles, and exclusionary perils (e.g. *Flood / Water logging* exclusion or *Unlicensed Driver* endorsements) with **exact page number citations**.

### Agent 3: Cross-Document Evidence Verification Agent
- **File**: `backend/app/agents/evidence_agent.py`
- Reconciles entity identifiers across documents (Vehicle Registration Plates, Property Address tokens).
- Compares accident dates across Claim Form, Police FIR, and Repair Invoices.
- Evaluates repair cost inflation: flags claims where `invoice_amount` exceeds `estimate_amount` by >20%.
- Queries the centralized database across historical claims to detect **duplicate invoice numbers**.

### Agent 4: Risk Assessment Agent
- **File**: `backend/app/agents/risk_agent.py`
- Aggregates findings from Agents 2 and 3 into an auditable 0–100 risk score with explicit point deductions:
  - Policy Invalidation: `25 pts`
  - Major Identifier Inconsistency: `20 pts`
  - Duplicate Invoice Detected: `20 pts`
  - Accident Date Discrepancy: `10 pts`
  - Cost Surge > 20%: `15 pts`
  - Missing Required Document: `10 pts`
  - Policy Exclusion Trigger: `15 pts`
  - Machine Learning Anomaly Outlier: `10 pts`
- Normalizes scores into **Low (0–29)**, **Medium (30–59)**, and **High (60–100)** risk bands.
- Strictly serves as an **investigation-priority indicator**, not fraud probability.

### Agent 5: Investigation Report Agent
- **File**: `backend/app/agents/report_agent.py`
- Synthesizes an executive claims briefing, policy verdict, evidence discrepancy matrix, and risk verdict.
- Formulates next-step recommendations: `routine_review`, `request_information`, `verify_conflict`, or `escalate`.

---

## 4. Hybrid Anomaly Detection Module (Rule-Based + ML Isolation Forest)

- **File**: `backend/app/ml/anomaly_detector.py`
- **Algorithm**: `sklearn.ensemble.IsolationForest` (100 estimators, contamination=0.08, StandardScaler preprocessing).
- **Features Extracted**:
  1. `claim_amount` (declared indemnity exposure)
  2. `estimated_damage_amount` (workshop/surveyor estimate)
  3. `amount_ratio` (`claim_amount / estimated_damage_amount`)
  4. `submission_lag_days` (`(submission_date - incident_date).days`)
  5. `is_motor` (binary category flag)
  6. `third_party_involved` (binary liability flag)
  7. `document_count` (uploaded records)
  8. `missing_doc_count` (missing mandatory proofs)
  9. `inconsistency_count` (cross-document mismatches)
  10. `high_severity_count` (critical contradiction count)
- **Explainability**: Identifies features deviating $\ge 1.75\sigma$ from baseline mean.
- **Model Governance**: Includes transparent limitations disclaimer highlighting that unsupervised outliers indicate statistical atypicality, not fraud certainty.

---

## 5. Claim Complexity Classification

- **File**: `backend/app/services/complexity_service.py`
- Deterministic multi-dimensional scoring evaluating:
  - Financial Exposure (thresholds at INR 75,000 and INR 250,000)
  - Multi-Party Liability (third-party vehicle or property involvement)
  - Documentary Conflict Severity (critical vs moderate contradictions)
  - Incomplete Evidence Dossiers (number of missing mandatory proofs)
  - Policy Endorsement and Exclusion Complexity
- Categorizes claims into **Low**, **Medium**, or **High** Complexity, assigning a recommended reviewer tier (`Claims Operations Officer`, `Senior Claims Adjuster`, or `SIU Fraud Specialist`).
