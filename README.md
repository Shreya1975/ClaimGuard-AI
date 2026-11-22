# ClaimGuard AI 2.0

### Evidence-Driven Multi-Agent AI Platform for Insurance Claims Investigation & Fraud Risk Assessment


[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18.3+-61DAFB.svg?logo=react&logoColor=black)](https://react.dev)
[![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-orange.svg)](https://langchain-ai.github.io/langgraph/)
[![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-blue.svg?logo=python&logoColor=white)](https://www.python.org)
[![Scikit-Learn](https://img.shields.io/badge/scikit--learn-Isolation%20Forest-F7931E.svg?logo=scikit-learn&logoColor=white)](https://scikit-learn.org)
[![Tailwind CSS](https://img.shields.io/badge/TailwindCSS-3.4+-38B2AC.svg?logo=tailwind-css&logoColor=white)](https://tailwindcss.com)
[![Tests Passing](https://img.shields.io/badge/Tests-28%2F28%20Passing-brightgreen.svg)]()


ClaimGuard AI 2.0 is an enterprise-oriented, explainable multi-agent
insurance claims investigation and risk assessment platform designed for
Property and Casualty (P&C) insurance, covering Motor and Property
claims.

Built using modern AI engineering and full-stack technologies, the
platform automates preliminary insurance claim investigation through a
coordinated multi-agent architecture. It integrates Large Language
Models (LLMs), Retrieval-Augmented Generation (RAG), Optical Character
Recognition (OCR), machine learning, and deterministic business rules to
process First Notice of Loss (FNOL) submissions, validate policy
coverage, verify evidence, detect anomalies, and generate explainable
investigation reports.

The platform combines **Agentic AI, Machine Learning, MLOps-related
practices, DevOps principles, and application security controls** to
deliver an intelligent, traceable, and human-governed claims
investigation workflow.

------------------------------------------------------------------------

## 1. Core Platform Capabilities

-   **Intelligent FNOL Intake:** Registers First Notice of Loss
    submissions with claimant details, incident information, financial
    exposure, and supporting documents.
-   **Multi-Document Ingestion & OCR:** Extracts information from
    digital PDFs and scanned documents using PyMuPDF and Tesseract OCR.
-   **RAG-Based Policy Validation:** Uses FAISS vector search, Sentence
    Transformers, and BM25 retrieval to identify relevant policy
    clauses, coverage limits, deductibles, and exclusions with
    page-level references.
-   **Cross-Document Evidence Verification:** Reconciles incident dates,
    vehicle registration numbers, property addresses, invoice
    references, and financial inconsistencies across claim documents.
-   **Hybrid Anomaly Detection:** Combines deterministic business rules
    with Scikit-learn Isolation Forest for multivariate statistical
    outlier detection.
-   **Explainable Risk Assessment:** Generates a transparent 0--100
    investigation-priority score using weighted risk factors and
    machine-learning signals.
-   **Claim Complexity Classification:** Categorizes claims into Low,
    Medium, and High complexity levels to support investigation
    prioritization.
-   **End-to-End Evidence Traceability:** Maintains relationships
    between claims, documents, extracted entities, page references,
    agent findings, risk assessments, and human decisions.
-   **Human-in-the-Loop Governance:** AI generates findings and
    recommendations, while authorized insurance professionals retain
    control over final claim adjudication.

------------------------------------------------------------------------

## 2. Multi-Agent AI Architecture

The core of ClaimGuard AI is a stateful **LangGraph StateGraph** where
five specialized agents collaborate through a shared workflow state.

### Five Specialized Agents

1.  **Document Extraction Agent:** Processes uploaded documents,
    performs OCR, extracts structured information, and identifies
    relevant claim entities.
2.  **Policy Validation Agent:** Uses RAG to retrieve relevant insurance
    policy clauses and validate coverage conditions.
3.  **Cross-Document Evidence Verification Agent:** Identifies
    inconsistencies, mismatched information, and duplicate references
    across supporting documents.
4.  **Risk Assessment Agent:** Calculates an explainable risk score
    using weighted findings, business rules, and anomaly detection
    results.
5.  **Investigation Report Agent:** Consolidates investigation findings
    into a structured report with recommendations for authorized
    reviewers.

### Workflow Architecture

``` mermaid
flowchart TD
    A["FNOL Claim Submission"] --> B["Agent 1: Document Extraction"]
    B --> C{"Parallel Processing"}
    C --> D["Agent 2: Policy Validation - RAG"]
    C --> E["Agent 3: Evidence Verification"]
    D --> F["Combined Investigation Findings"]
    E --> F
    F --> G["Hybrid Anomaly Detection"]
    G --> H["Claim Complexity Classification"]
    H --> I["Agent 4: Risk Assessment"]
    I --> J["Agent 5: Investigation Report"]
    J --> K["Human Review Required"]
    K --> L["Authorized Claims Officer"]
    L --> M["Final Claim Adjudication"]
```

### Architecture Highlights

-   Stateful multi-agent orchestration using LangGraph.
-   Parallel execution of policy validation and evidence verification.
-   Integration of LLM-based reasoning with deterministic Python logic.
-   Shared state management across specialized agents.
-   Human-in-the-Loop checkpoint before final claim adjudication.

------------------------------------------------------------------------

## 3. Technology Stack

### Frontend

  Technology     Purpose
  -------------- ----------------------------------------
  React 18       Component-based user interface
  TypeScript     Type-safe frontend development
  Vite           Frontend development and build tooling
  Tailwind CSS   Responsive UI styling
  Recharts       Interactive charts and analytics
  Lucide React   Interface icons
  Axios          REST API communication
  React Router   Client-side navigation

### Backend

  Technology           Purpose
  -------------------- ------------------------------------
  Python 3.11 / 3.12   Core backend development
  FastAPI              REST API development
  LangGraph            Multi-agent workflow orchestration
  LangChain            LLM application integration
  SQLAlchemy 2.0       Database ORM
  Pydantic             Data validation and schemas
  PostgreSQL 16        Relational database
  SQLite               Local development database
  JWT                  Authentication
  bcrypt               Password hashing

### Artificial Intelligence & Machine Learning

  Technology              Purpose
  ----------------------- ------------------------------------------
  Google Gemini API       LLM integration and structured reasoning
  Scikit-learn            Machine learning
  Isolation Forest        Unsupervised anomaly detection
  Sentence Transformers   Semantic text embeddings
  FAISS                   Vector similarity search
  BM25                    Keyword-based document retrieval
  Joblib                  Model serialization and persistence

### Document Intelligence

  Technology      Purpose
  --------------- ------------------------------
  PyMuPDF         PDF text extraction
  Tesseract OCR   Scanned document recognition
  Pytesseract     Python OCR integration
  Pillow          Image processing

### DevOps, MLOps & Security Technologies

  Technology / Practice              Purpose
  ---------------------------------- -----------------------------------------------
  Docker                             Application containerization
  Docker Compose                     Multi-service orchestration
  Nginx                              Frontend production serving and reverse proxy
  Pytest                             Automated testing and workflow validation
  Joblib                             Machine-learning model persistence
  Git and GitHub                     Version control
  JWT and bcrypt                     Authentication and password security
  Role-Based Access Control (RBAC)   Access management
  Audit Logging                      Investigation and user activity traceability

------------------------------------------------------------------------

## 4. Engineering Practices & Implementation Concepts

### 4.1 Agentic AI Engineering

-   Specialized AI agents with clearly defined responsibilities.
-   Stateful workflow orchestration using LangGraph.
-   Shared-state communication between agents.
-   Parallel execution of independent investigation tasks.
-   Combination of LLM reasoning and deterministic rule-based
    processing.
-   Human-in-the-Loop decision governance.

### 4.2 Machine Learning & MLOps-Related Practices

The platform incorporates practical MLOps-related concepts for
integrating and managing its machine-learning anomaly detection
component.

-   Isolation Forest model training and integration.
-   Model serialization and persistence using Joblib.
-   Reusable model loading for backend inference.
-   Feature-based anomaly detection.
-   Integration of ML predictions into the investigation workflow.
-   Automated testing of anomaly detection and related application
    workflows.

### 4.3 DevOps & Deployment Practices

-   Containerization of frontend and backend applications using Docker.
-   Multi-service application orchestration through Docker Compose.
-   Separate Dockerfiles for frontend and backend.
-   Nginx-based frontend production serving.
-   Environment-based application configuration.
-   Git-based source control and version management.
-   Automated application testing using Pytest.

### 4.4 Application Security & SecOps Principles

-   JWT-based authentication.
-   Role-Based Access Control for different user roles.
-   bcrypt password hashing.
-   User-specific data access restrictions.
-   Protected API endpoints.
-   Environment-based configuration for sensitive credentials.
-   Audit logging for important user and system activities.
-   Human authorization for final claim decisions.

> **Scope clarification:** These are implemented application-security
> controls and secure development practices. They should not be
> presented as a complete automated SecOps monitoring platform or
> security operations pipeline.

------------------------------------------------------------------------

## 5. Repository Structure

``` text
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

------------------------------------------------------------------------

## 6. Quick Start Installation Guide

### Prerequisites

-   Python 3.11 or 3.12
-   Node.js 18+
-   npm
-   Docker and Docker Compose (optional)
-   Tesseract OCR
-   Google Gemini API key

### 6.1 Clone the Repository

``` bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd ClaimGuard-AI
```

### 6.2 Backend Setup

``` bash
cd backend

python -m venv venv
```

Activate the virtual environment on Windows:

``` powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

``` bash
pip install -r requirements.txt
```

Configure the `.env` file with the required API key and database
settings.

Initialize demonstration data:

``` bash
python seed_demo_data.py
```

Start the backend:

``` bash
uvicorn app.main:app --reload --port 8000
```

-   Backend API: `http://localhost:8000`
-   Interactive API documentation: `http://localhost:8000/docs`

### 6.3 Frontend Setup

Open another terminal:

``` bash
cd frontend

npm install

npm run dev
```

Frontend: `http://localhost:5173` (or the URL displayed by Vite).

### 6.4 Docker Deployment

From the project root:

``` bash
docker-compose up --build
```
## 6.5 Pre-Configured Demonstration Accounts

| Role | Email | Password | Access Level |
| :--- | :--- | :--- | :--- |
| **Claims Officer** | `officer@claimguard.ai` | `Officer@123` | FNOL intake, running investigations, routine adjudication |
| **Senior Investigator** | `investigator@claimguard.ai` | `Investigator@123` | SIU fraud alerts, duplicate invoice cross-checks, escalations |
| **Administrator** | `admin@claimguard.ai` | `Admin@123` | System oversight, full audit ledger access, configuration |

------------------------------------------------------------------------

## 7. Testing & Quality Assurance

The project includes automated Pytest suites covering major application
workflows.

Run tests:

``` bash
cd backend

pytest tests/ -v
```

**Documented test result: 28 tests passed.**

Test coverage includes:

-   Five-agent workflow lifecycle.
-   API route handlers.
-   Authentication and role-based access.
-   Customer data isolation.
-   PDF extraction and document classification.
-   RAG-based policy validation.
-   Cross-document evidence verification.
-   Duplicate invoice detection.
-   Isolation Forest anomaly detection.
-   Claim complexity classification.
-   Human review and audit workflows.

------------------------------------------------------------------------

## 8. Security & Responsible AI

ClaimGuard AI follows a responsible AI approach:

-   AI-generated findings are explainable and traceable.
-   Risk scores support investigation prioritization rather than
    automatic fraud determination.
-   Anomaly detection does not establish proof of fraud.
-   Human authorization is required for final claim adjudication.
-   Role-based permissions restrict access to application functionality.
-   Audit logs support accountability and investigation traceability.

------------------------------------------------------------------------

## 9. Future Enhancements

-   Advanced fraud pattern detection using graph-based machine learning.
-   Cloud-native deployment and scalable inference.
-   Model performance monitoring and model version management.
-   Advanced explainability dashboards.
-   Multimodal document intelligence.
-   Integration with external insurance data sources.
-   Automated model retraining and evaluation pipelines.

------------------------------------------------------------------------

## 10. Project Information

  -----------------------------------------------------------------------
  Attribute                           Details
  ----------------------------------- -----------------------------------
  Project Name                        ClaimGuard AI 2.0

  Domain                              InsurTech -- Motor and Property
                                      Insurance

  Category                            Agentic AI, Generative AI, Machine
                                      Learning, Full-Stack Development

  Architecture                        Multi-Agent AI with
                                      Human-in-the-Loop Governance

  Engineering Concepts                RAG, MLOps-related practices,
                                      DevOps, Application Security, REST
                                      APIs, Containerization, Automated
                                      Testing

  Primary Technologies                Python, React, FastAPI, LangGraph,
                                      LangChain, Google Gemini, FAISS,
                                      Scikit-learn, PostgreSQL, Docker
  -----------------------------------------------------------------------

**Data Disclaimer:** All demonstration claim records, policy schedules,
claimant details, invoices, and supporting documents are synthetic and
created for development and demonstration purposes.

------------------------------------------------------------------------


