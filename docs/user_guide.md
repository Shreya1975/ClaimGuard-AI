# ClaimGuard AI – User Operations Guide

## 1. Introduction & User Roles

**ClaimGuard AI** is designed for claims adjusters, Special Investigation Unit (SIU) detectives, and insurance operations managers. The platform accelerates claims investigation while ensuring full human oversight and regulatory compliance.

### User Roles & Permissions
| Role | Recommended Persona | Responsibilities & Access |
| :--- | :--- | :--- |
| **Claims Officer (`officer`)** | Front-line claims adjuster | Uploads claim files, triggers investigations, reviews routine claims, authorizes settlements. |
| **Senior Investigator (`investigator`)** | SIU Fraud Investigator | Handles high-risk claims, reviews duplicate invoice alerts, initiates field surveyor visits. |
| **System Administrator (`admin`)** | IT & Compliance Manager | Configures risk thresholds, manages user accounts, inspects tamper-evident audit logs. |

---

## 2. Getting Started & Logging In

1. Open your web browser and navigate to `http://localhost:3000` (or `http://localhost:8000` if accessing the bundled application).
2. On the **Sign In** screen, enter your authorized credentials:
   - **Claims Officer**: `officer@claimguard.ai` / `Officer@123`
   - **SIU Investigator**: `investigator@claimguard.ai` / `Investigator@123`
   - **System Admin**: `admin@claimguard.ai` / `Admin@123`
3. Click **Sign In**. Upon successful authentication, your session token is stored securely, and you are redirected to the **Claims Intelligence Dashboard**.

---

## 3. Navigating the Claims Dashboard

The main dashboard provides real-time visibility into claims portfolio health:
- **KPI Metrics Cards**:
  - **Total Claims Ingested**: Active claims across motor and property lines.
  - **Pending Investigation**: Claims awaiting agent processing.
  - **Action Required**: Claims flagged for human review or clarification.
  - **High-Risk Alerts**: Claims scored in the high-risk bracket requiring immediate attention.
- **Risk Category Distribution**: Real-time donut chart categorizing claims into Low (0–29), Medium (30–59), and High (60–100) risk tiers.
- **Recent Claims Table**: Searchable and filterable list of claims with instant status indicators.

---

## 4. Submitting a New Claim & Uploading Documents

### Step 1: Submit Claim Header
1. Click **Submit New Claim** from the left navigation bar.
2. Select the **Insurance Category**:
   - **Motor Vehicle Insurance**: Accident damage, bumper collisions, total loss.
   - **Property Insurance**: Fire, water damage, structural loss, burglary.
3. Fill in the initial metadata:
   - **Customer Name**: e.g., `Rahul Sharma`
   - **Policy Number**: e.g., `POL-MOT-2026-7891`
   - **Incident Date**: e.g., `2026-10-12`
   - **Estimated Loss Amount**: e.g., `45,000`
4. Click **Create Claim File**.

### Step 2: Upload Supporting Documents
1. In the claim file, navigate to the **Documents** tab.
2. Review the **Required Documents Checklist**:
   - For Motor: Policy Document, Claim Form, Vehicle Registration (RC), Repair Estimate, Repair Invoice, Damage Photographs.
   - For Property: Policy Document, Claim Form, Ownership Deed, Fire/Police Report, Repair Estimate, Contractor Invoice.
3. Drag and drop or browse to select your PDF/image files.
4. Click **Upload Documents**. The system will automatically store, index, and prepare the files for agent ingestion.

---

## 5. Running the Multi-Agent Investigation

1. Once documents are uploaded, click the prominent **Run Multi-Agent Investigation** button.
2. The LangGraph StateGraph pipeline triggers immediately:
   - **Agent 1 (Extraction)**: Extracts structured text and values, executing OCR if necessary.
   - **Agent 2 (Policy Validation)**: Queries the RAG policy vector database for period validity, limits, deductibles, and exclusions.
   - **Agent 3 (Evidence Verification)**: Cross-examines dates, vehicle plates, property addresses, and runs database-wide duplicate invoice checks.
   - **Agent 4 (Risk Assessment)**: Evaluates all findings through the transparent 0–100 scoring model.
   - **Agent 5 (Report Generation)**: Synthesizes findings into an executive report with recommended next steps.
3. Upon pipeline completion (~3 to 5 seconds), the view updates automatically to display the complete investigation dossier.

---

## 6. Reviewing Findings & The Explainable Risk Score

### 6.1. Explainable Risk Gauge
- The risk score gauge presents the calculated score on a 0–100 scale:
  - **Green (0–29)**: Low Risk. Standard claim with matching evidence.
  - **Yellow (30–59)**: Medium Risk. Minor date variance, missing photo, or estimate surge >20%.
  - **Red (60–100)**: High Risk. Expired policy, duplicate invoice, or vehicle registration mismatch.
- **Point Breakdown**: Click on the risk score to view the itemized point deductions (e.g., `+20 pts for Duplicate Invoice ID INV-1001`).

### 6.2. Policy Validation & Grounded Citations
- View active policy dates vs. the claimed incident date.
- Review retrieved policy clauses with **exact page number citations** (e.g., *"Section 4, Page 2: Flood and Inundation Exclusion"*).

### 6.3. Cross-Document Discrepancy Matrix
- Compare extracted fields across multiple documents side-by-side:
  - E.g., Claim Form states accident date is `2026-10-12`, while Repair Invoice states `2026-10-10`.
  - Severity level (`Low`, `Medium`, `High`) is clearly labeled for each discrepancy.

---

## 7. Human Review & Adjudication Workflow

ClaimGuard AI adheres strictly to the principle that **the AI advises; the human decides**. The AI will never automatically reject a claim or disburse funds.

### Adjudication Options:
1. **Approve Claim**:
   - Enter the finalized **Approved Settlement Amount** (accounting for policy deductible).
   - Add adjuster notes and optional settlement stipulations (e.g., salvage surrender).
   - Click **Submit Final Approval**.
2. **Reject Claim**:
   - Enter the legal rejection justification citing the policy exclusion or invalidation finding.
   - Click **Confirm Rejection**.
3. **Request Additional Information**:
   - Select missing documents (e.g., Vehicle RC or Surveyor Report).
   - Generates an informational request letter for the claimant.
4. **Escalate to SIU (Special Investigation Unit)**:
   - For high-risk claims exhibiting duplicate billing or suspicious inconsistencies.
   - Routes the file to senior fraud investigators for field verification.

---

## 8. Compliance & Audit History

To review the complete history of any claim:
1. Navigate to the **Audit History** tab within the claim view (or click **Audit Trail** in the main navigation).
2. The audit ledger displays every single event in chronological sequence:
   - Document upload timestamp and original filename.
   - Agent execution durations and state changes.
   - Risk score evaluations.
   - Adjuster review decisions with user IDs, IP addresses, and exact timestamps.
3. This audit trail is immutable and provides compliance readiness for insurance regulatory reviews.
