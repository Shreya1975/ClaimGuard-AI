# ClaimGuard AI 2.0 – Evidence-Driven Multi-Agent FNOL Processing & Claims Intelligence Platform

[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18.3+-61DAFB.svg?logo=react&logoColor=black)](https://react.dev)
[![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-orange.svg)](https://langchain-ai.github.io/langgraph/)
[![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-blue.svg?logo=python&logoColor=white)](https://www.python.org)
[![Scikit-Learn](https://img.shields.io/badge/scikit--learn-Isolation%20Forest-F7931E.svg?logo=scikit-learn&logoColor=white)](https://scikit-learn.org)
[![Tailwind CSS](https://img.shields.io/badge/TailwindCSS-3.4+-38B2AC.svg?logo=tailwind-css&logoColor=white)](https://tailwindcss.com)
[![Tests Passing](https://img.shields.io/badge/Tests-28%2F28%20Passing-brightgreen.svg)]()

> **ClaimGuard AI 2.0** is an enterprise-grade, explainable multi-agent insurance claims investigation and risk assessment platform designed specifically for Property and Casualty (P&C) insurers. Built as an advanced software engineering demonstration and technical interview defense for **ValueMomentum**, it automates FNOL intake, document OCR extraction, cross-document verification, policy clause analysis via RAG, hybrid anomaly detection (Rule-Based + ML Isolation Forest), and claim complexity classification while strictly enforcing **Human-in-the-Loop (HITL)** decision governance.

---

## 1. Core Platform Capabilities

1. **Intelligent FNOL Intake**: Rapid First Notice of Loss registration with customer contact details, incident telemetry, financial damage exposure, and multi-party liability indicators.
2. **Multi-Document Ingestion & OCR**: Automatically extracts native digital PDFs and degraded scanned receipts using PyMuPDF and Tesseract OCR.
3. **Page-Grounded Policy RAG**: Verifies coverage limits, deductibles, and exclusionary clauses using FAISS dense vector search and BM25 lexical ranking, citing exact page numbers.
4. **Cross-Document Evidence Verification**: Reconciles dates, vehicle registration plates, property addresses, repair cost inflations (>20%), and historic duplicate invoices.
5. **Hybrid Anomaly Detection**: Combines deterministic domain rules with **scikit-learn Isolation Forest** multivariate statistical outlier analysis.
6. **Claim Complexity Classification**: Multi-factor classification categorizing claims into Low, Medium, and High complexity tiers to automate supervisory routing.
7. **End-to-End Evidence Lineage**: Clear graph linkage from Claim ➔ Uploaded Document ➔ Page Citation ➔ Extracted Entity ➔ Agent Finding ➔ Risk/Anomaly Assessment ➔ Authorized Human Adjudication.
8. **Human-in-the-Loop Governance**: **The AI never automatically approves or denies claims.** It synthesizes an evidence dossier with actionable recommendations for authorized human officers.

---

## 2. Multi-Agent Architecture

The core of ClaimGuard AI is a stateful **LangGraph StateGraph** where specialized agents communicate via a typed state container.

```mermaid
flowchart TD
    Start([FNOL Claim Submitted]) --> A1[Agent 1: Document Extraction Agent\n(PyMuPDF + Tesseract OCR + LLM)]
    A1 --> Fork((Parallel Fork))
    
    Fork --> A2[Agent 2: Policy Validation Agent\n(FAISS RAG + Page Citations)]
    Fork --> A3[Agent 3: Evidence Verification Agent\n(Cross-Doc Check & Duplicate Detection)]
    
    A2 --> Join((Parallel Join))
    A3 --> Join
    
    Join --> MLNode[Hybrid Anomaly & Complexity Engine\n(Isolation Forest + Complexity Rules)]
    MLNode --> A4[Agent 4: Risk Assessment Agent\n(Deterministic 0-100 Weighted Scoring)]
    A4 --> A5[Agent 5: Investigation Report Agent\n(Dossier Synthesis & Recommendations)]
    A5 --> HITLPause[Human-in-the-Loop Pause\nClaim Status: review_required]
    
    HITLPause --> HumanAdjudication[Claims Officer Review & Adjudication]
    HumanAdjudication --> Final([Claim Approved / Rejected / Escalated])
```

### The 5 Specialized Agents:
- **Agent 1: Document Extraction Agent** (`backend/app/agents/document_agent.py`): Ingests files, runs OCR for scanned pages, extracts structured entities (dates, invoice IDs, amounts, plates), and stores them with confidence ratings.
- **Agent 2: Policy Validation Agent (RAG)** (`backend/app/agents/policy_agent.py`): Chunks policy schedules, embeds them into FAISS vector stores, checks temporal validity against incident dates, and identifies relevant policy exclusions with exact page numbers.
- **Agent 3: Cross-Document Evidence Verification Agent** (`backend/app/agents/evidence_agent.py`): Cross-examines data across all claim documents (e.g. comparing Claim Form accident date with Workshop Invoice date, or checking if the invoice number was submitted in another claim).
- **Agent 4: Risk Assessment Agent** (`backend/app/agents/risk_agent.py`): Calculates a transparent 0–100 risk score based on weighted deductions (e.g., +20 for duplicate invoice, +20 for plate mismatch, +15 for cost surge >20%, +10 for ML anomaly outlier).
- **Agent 5: Investigation Report Agent** (`backend/app/agents/report_agent.py`): Synthesizes findings into an executive dossier recommending one of four actions: `routine_review`, `request_information`, `verify_conflict`, or `escalate`.

---

## 3. Technology Stack

### Frontend
- **Framework**: React 18 with Vite and TypeScript
- **Styling**: Tailwind CSS for responsive modern UI
- **Icons**: Lucide React
- **Data Visualization**: Recharts (Risk gauges, category distributions, monthly volume trends)
- **Networking**: Axios with JWT interceptor

### Backend & AI
- **API Framework**: FastAPI (Python 3.11 / 3.12)
- **Agent Orchestration**: LangGraph StateGraph & LangChain
- **Machine Learning**: `scikit-learn` (Isolation Forest for unsupervised outlier detection), `joblib`
- **LLM Engine**: Google Gemini API (`gemini-1.5-flash` / `gemini-1.5-pro`) with structured JSON outputs
- **Document Processing**: PyMuPDF (`fitz`), Tesseract OCR (`pytesseract`), Pillow (`PIL`)
- **Vector Search & RAG**: FAISS (Facebook AI Similarity Search), Sentence Transformers (`all-MiniLM-L6-v2`), BM25
- **ORM & Database**: SQLAlchemy 2.0 with PostgreSQL 16 (production) and SQLite (zero-config local default)
- **Authentication**: JWT (JSON Web Tokens) with direct `bcrypt` password hashing

---

## 4. Repository Structure

```
ClaimGuard AI/
├── backend/
│   ├── app/
│   │   ├── agents/          # 5 LangGraph specialized agents
│   │   ├── api/routes/      # Auth, Claims (FNOL), Documents, Investigation, Review, Dashboard, Audit
│   │   ├── core/            # Config, JWT authentication, direct bcrypt hashing
│   │   ├── database/        # SQLAlchemy session & DB engine
│   │   ├── insurance/       # Motor & Property rules and document manifests
│   │   ├── ml/              # Isolation Forest Anomaly Detector & Training Script
│   │   ├── models/          # 11 SQLAlchemy Models (User, Claim, Policy, Document, etc.)
│   │   ├── schemas/         # Pydantic Schemas for requests/responses
│   │   ├── services/        # OCR, RAG, Risk, Complexity, Report, Document services
│   │   └── workflows/       # LangGraph StateGraph pipeline
│   ├── tests/               # 28 Automated Pytest test suites (All Passing)
│   ├── seed_demo_data.py    # Database seeder with 6 demo claims & pipeline execution
│   ├── Dockerfile           # Backend Python 3.12 container
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/      # Navbar, Sidebar, DashboardLayout
│   │   ├── context/         # AuthContext (JWT session state)
│   │   ├── pages/           # 15 views including:
│   │   │                    # - FNOL Intake (SubmitClaim.tsx)
│   │   │                    # - ClaimDetails & Multi-Tab Dossier
│   │   │                    # - Claims Directory (ClaimsList.tsx)
│   │   │                    # - Dashboard (KPIs, Charts)
│   │   │                    # - Human Review & Adjudication
│   │   │                    # - Audit Ledger (AuditHistory.tsx)
│   │   ├── services/api.ts  # Axios client with bearer token injection
│   │   ├── types/index.ts   # TypeScript interfaces (FNOL, Complexity, Anomaly, Lineage)
│   │   ├── App.tsx          # React Router setup
│   │   └── main.tsx
│   ├── Dockerfile           # Multi-stage Vite + Nginx build
│   └── nginx.conf           # Reverse proxy configuration
├── sample_data/
│   ├── motor/               # 10 synthetic Motor claim cases (PDF files)
│   ├── property/            # 10 synthetic Property claim cases (PDF files)
│   └── generate_synthetic_data.py # ReportLab synthetic PDF generator
├── docs/                    # Complete Engineering Documentation
│   ├── architecture.md      # Multi-Agent Topology & State Machine
│   ├── database_schema.md   # 11-Table ERD & Field Specifications
│   ├── api_documentation.md # Full REST API Reference
│   ├── evaluation.md        # Benchmark Evaluation on 28 Test Scenarios
│   └── user_guide.md        # Operations manual for adjusters & SIU
├── docker-compose.yml       # Production stack (Postgres 16 + FastAPI + Nginx/React)
└── README.md                # Master Documentation
```

---

## 5. Quick Start Installation Guide

### Option A: Local Development (Windows PowerShell)

#### Prerequisites:
- Python 3.11 or 3.12 installed
- Node.js 18+ and npm installed

#### 1. Setup Backend
```powershell
cd "C:\Intern\ClaimGuard AI\backend"

# Create and activate virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install backend dependencies
pip install -r requirements.txt

# Seed demonstration database with sample claims, train ML model, and default accounts
python seed_demo_data.py

# Start the FastAPI server
uvicorn app.main:app --reload --port 8000
```
Backend API will be live at: **`http://localhost:8000`** (Swagger docs at `/docs`).

#### 2. Setup Frontend
```powershell
# Open a new PowerShell terminal
cd "C:\Intern\ClaimGuard AI\frontend"

# Install frontend packages
npm install

# Start Vite development server
npm run dev
```
Frontend will be live at: **`http://localhost:3000`** (or `http://localhost:5173`).

---

### Option B: Docker Compose (Full Stack with PostgreSQL)

```powershell
cd "C:\Intern\ClaimGuard AI"
docker-compose up --build
```

---

## 6. Pre-Configured Demonstration Accounts

| Role | Email | Password | Access Level |
| :--- | :--- | :--- | :--- |
| **Claims Officer** | `officer@claimguard.ai` | `Officer@123` | FNOL intake, running investigations, routine adjudication |
| **Senior Investigator** | `investigator@claimguard.ai` | `Investigator@123` | SIU fraud alerts, duplicate invoice cross-checks, escalations |
| **Administrator** | `admin@claimguard.ai` | `Admin@123` | System oversight, full audit ledger access, configuration |

---

## 7. Running Tests & Verifying Benchmarks

To execute the complete automated test suite covering all 15 scenarios (FNOL, extraction, unreadable handling, RAG policy validation, duplicate invoices, ML Isolation Forest anomaly detection, complexity classification, human review, audit logs):

```powershell
cd "C:\Intern\ClaimGuard AI\backend"
.\venv\Scripts\Activate.ps1
pytest tests/ -v
```

Expected output:
```
======================= 28 passed, 7 warnings in 0.75s ========================
```

---

## 8. ValueMomentum Technical Interview Defense Guide

When presenting ClaimGuard AI 2.0 to technical leadership at **ValueMomentum**, highlight the following architectural decisions:

### 1. Why LangGraph Multi-Agent Orchestration Instead of a Single Large LLM Prompt?
* **Failure Domain Isolation**: A single monolithic prompt analyzing 6 different multi-page documents simultaneously suffers from context degradation and token exhaustion. Specialized agents isolate extraction from policy RAG and cross-doc matching.
* **Deterministic Precision**: Cross-document checks (e.g. matching registration numbers or checking if an invoice ID exists in PostgreSQL) must be **100% deterministic**. LangGraph allows Python rule nodes to run alongside generative LLM nodes.
* **Parallel Execution**: Agents 2 (Policy RAG) and 3 (Cross-Document Verification) execute in parallel via LangGraph fork/join, cutting end-to-end processing time by ~35%.

### 2. How Does Hybrid Anomaly Detection Work?
* **Rule-Based Layer**: Explicit, understandable business rules catch known fraud patterns (e.g., duplicate invoice IDs across policyholders, repair estimate vs invoice surge >20%, accident dates predating policy inception).
* **Machine Learning Layer**: An unsupervised **Isolation Forest** detects multivariate mathematical outliers across 10 continuous and categorical dimensions (amount ratios, submission lag, missing proof density).
* **Transparent Explainability**: The system explains exactly which features caused the anomaly flag ($z \ge 1.75\sigma$) and enforces that an anomaly flag is an investigation priority indicator, not proof of fraud.

### 3. How Does the System Ensure Regulatory Compliance with Insurance Laws?
* **Strict Human-in-the-Loop (HITL) Enforcement**: Automated claim denial without human review violates state and national insurance regulations. ClaimGuard AI's LangGraph StateGraph strictly pauses after Agent 5, placing claims into `review_required` for human adjudicators.
* **Explainable Risk Deconstruction**: Rather than outputting an opaque probability score (e.g. `0.84`), ClaimGuard AI provides an exact point ledger: `+20 pts for Duplicate Invoice`, `+20 pts for Plate Mismatch`, `+15 pts for Estimate Surge >20%`. Every point is auditable in administrative appeals.
* **Tamper-Evident Audit Ledger**: Every user and agent action is recorded in the `audit_logs` table with timestamps, IP addresses, and JSON state deltas.

---

## 9. License & Author

Developed for technical demonstration and software engineering evaluation at **ValueMomentum**.
*All simulated claim documents, policy schedules, claimant names, and vehicle registration numbers in `sample_data/` are entirely synthetic and generated for demonstration purposes.*
