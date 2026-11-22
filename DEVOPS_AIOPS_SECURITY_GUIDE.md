# ClaimGuard AI – DevOps, AIOps Monitoring & SecOps Technical Guide

This document is an exhaustive, production-grade reference and final-year engineering interview guide detailing the **DevOps (Development & Operations)**, **AIOps (Artificial Intelligence Observability & Operations)**, and **SecOps (Security & Access Control Operations)** architecture implemented in **ClaimGuard AI**.

---

## Table of Contents
1. [What DevOps Means in ClaimGuard AI](#1-what-devops-means-in-claimguard-ai)
2. [What Docker and Docker Compose Do](#2-what-docker-and-docker-compose-do)
3. [What GitHub Actions Does (CI/CD Pipeline)](#3-what-github-actions-does-cicd-pipeline)
4. [What AIOps Means in Multi-Agent Systems](#4-what-aiops-means-in-multi-agent-systems)
5. [What Prometheus and Grafana Do](#5-what-prometheus-and-grafana-do)
6. [What Agent Execution Monitoring Means](#6-what-agent-execution-monitoring-means)
7. [What SecOps Means in Claims Processing](#7-what-secops-means-in-claims-processing)
8. [How Role-Based Access Control (RBAC) Protects Customer Data](#8-how-role-based-access-control-rbac-protects-customer-data)
9. [How to Start and Stop the Services](#9-how-to-start-and-stop-the-services)
10. [How to Access and Use the Grafana Dashboard](#10-how-to-access-and-use-the-grafana-dashboard)
11. [How to Test Each Implemented Feature](#11-how-to-test-each-implemented-feature)
12. [Technical Interview Q&A for ValueMomentum & InsurTech Roles](#12-technical-interview-qa-for-valuemomentum--insurtech-roles)

---

## 1. What DevOps Means in ClaimGuard AI

In traditional academic or prototype software, applications are often developed on a single workstation with manual setup steps ("works on my machine"). When transferred to evaluation servers or production, they suffer from missing system libraries, mismatched Python versions, environment variable leaks, and database connectivity issues.

**In ClaimGuard AI, DevOps establishes an automated, reproducible bridge between software engineering and IT operations:**
- **Reproducible Environments:** ClaimGuard AI relies on C-extensions and system-level binaries (Tesseract OCR for optical character recognition, Poppler/PyMuPDF for PDF rendering, and FAISS for vector search). Containerizing the environment ensures identical execution across Windows, Linux, macOS, and cloud hosts.
- **Continuous Integration (CI):** Every code change automatically triggers regression tests, frontend typechecks, and security vulnerability scans before code can be merged.
- **Automated Configuration Management:** Application credentials, JWT signing keys, and database URLs are isolated into standardized environment configurations (`.env`), completely eliminating hardcoded secrets.
- **Separation of Concerns:** The multi-tier architecture (PostgreSQL, FastAPI backend, React SPA, Prometheus scraper, Grafana dashboard) is decoupled into standalone, independently scalable micro-services.

---

## 2. What Docker and Docker Compose Do

### Backend Dockerfile (`backend/Dockerfile`)
The backend image uses a Debian-based `python:3.12-slim` base image. It performs the following operations:
1. **Installs System Dependencies:** Installs `tesseract-ocr`, `tesseract-ocr-eng`, `libgl1`, and `libglib2.0-0` for image processing and OCR.
2. **Caches Python Packages:** Copies `requirements.txt` and runs `pip install --no-cache-dir` before copying application code, leveraging Docker layer caching to keep builds fast.
3. **Creates Safe Runtime Storage:** Pre-creates `/app/uploads` and `/app/faiss_indexes` directories for document uploads and vector stores.
4. **Exposes Service Port:** Exposes port `8000` and launches Uvicorn as a non-blocking ASGI web server.

### Frontend Dockerfile (`frontend/Dockerfile`)
The frontend uses a **multi-stage build** to optimize container size and security:
- **Stage 1 (Build):** Uses `node:20-alpine` to install NPM dependencies and compile TypeScript/Vite assets into minified static HTML, CSS, and JS bundles (`/app/dist`).
- **Stage 2 (Runtime):** Uses an ultra-lightweight `nginx:alpine` image. It copies only the compiled static assets and `nginx.conf`, discarding Node.js, source code, and developer tooling. This reduces image size from ~800MB to under ~25MB.
- **Reverse Proxy Routing:** The embedded Nginx server handles client routing (`try_files $uri $uri/ /index.html;`) and reverse-proxies `/api/` calls directly to `http://backend:8000/api/`.

### Docker Compose Orchestration (`docker-compose.yml`)
Docker Compose coordinates 5 interdependent services within a unified, private Docker bridge network:

```
                          ┌──────────────────────────┐
                          │   Client / Web Browser   │
                          └─────────────┬────────────┘
                                        │
                 ┌──────────────────────┼──────────────────────┐
                 │ :3000                │ :8000                │ :3001
                 ▼                      ▼                      ▼
         ┌───────────────┐      ┌───────────────┐      ┌───────────────┐
         │   Frontend    │─────▶│    Backend    │◀─────│    Grafana    │
         │ (Nginx/React) │ /api │   (FastAPI)   │      │  (Dashboard)  │
         └───────────────┘      └───────┬───────┘      └───────▲───────┘
                                        │                      │
                         ┌──────────────┴──────┐               │ PromQL
                         ▼                     ▼               │
                 ┌───────────────┐     ┌───────────────┐       │
                 │   Database    │     │  Prometheus   │───────┘
                 │ (PostgreSQL)  │     │   (Scraper)   │ :9090
                 └───────────────┘     └───────────────┘
```

1. **`db` (PostgreSQL 16):** Database service with health checks (`pg_isready`). Mounts a persistent Docker volume (`pgdata`) so claim records survive container restarts.
2. **`backend` (FastAPI):** Waits for `db` to pass health checks (`condition: service_healthy`) before launching. Injects database credentials and environment secrets dynamically.
3. **`frontend` (Nginx + React):** Exposes port `3000` to the host, proxying API calls to `backend:8000`.
4. **`prometheus` (Prometheus 2.50):** Periodically scrapes `http://backend:8000/metrics` every 5 seconds.
5. **`grafana` (Grafana 10.3):** Visualizes telemetry at port `3001`. Automatically provisions Prometheus as its default datasource and loads the pre-configured ClaimGuard dashboard.

---

## 3. What GitHub Actions Does (CI/CD Pipeline)

The workflow file [ci.yml](file:///C:/Intern/ClaimGuard%20AI/.github/workflows/ci.yml) executes automatically on every `push` and `pull_request` to `main` and `master`.

### Pipeline Architecture:
```mermaid
flowchart TD
    A[Git Push / PR to main] --> B[GitHub Actions Runner]
    B --> C[Job 1: Backend Tests & SecOps Audit]
    B --> D[Job 2: Frontend Build & Typecheck]
    
    C --> C1[Set up Python 3.12]
    C1 --> C2[Install Tesseract OCR & Poppler]
    C2 --> C3[Install Python Requirements]
    C3 --> C4[pip-audit Security Vulnerability Check]
    C4 --> C5[Run Pytest Suite: 47/47 Tests]
    
    D --> D1[Set up Node.js 20]
    D1 --> D2[npm ci Clean Install]
    D2 --> D3[tsc Typecheck & Vite Production Build]
    
    C5 --> E{All Checks Pass?}
    D3 --> E
    E -->|Yes| F[Build Approved / Ready to Deploy]
    E -->|No| G[Build Fails / Merge Blocked]
```

### Benefits:
- **Prevents Broken Commits:** Changes that break API contracts, database queries, or agent workflows are blocked before hitting the repository.
- **Dependency Security Auditing:** Uses `pip-audit` to cross-reference every Python library against the Python Packaging Advisory Database (PyPA) for known Common Vulnerabilities and Exposures (CVEs).
- **TypeScript Integrity:** Verifies frontend types and builds the production bundle to guarantee that no broken imports or missing properties reach users.

---

## 4. What AIOps Means in Multi-Agent Systems

Standard web applications only monitor simple HTTP error rates and server CPU usage. However, in **Multi-Agent AI Systems**, failures are nuanced:
- An LLM agent may succeed with HTTP 200 while hallucinating or timing out internally.
- An OCR step may stall on complex scanned images without throwing a fatal crash.
- A vector database query might degrade in latency as embedding dimensions grow.
- Cascading agent workflows (Agent 1 ➔ Agent 2 ➔ ... ➔ Agent 5) can cause cumulative latency spikes that frustrate end-users.

**AIOps (Artificial Intelligence for IT Operations) in ClaimGuard AI provides:**
1. **Per-Agent Telemetry:** Independent tracking of execution status, duration, and failure counts for each of the 5 agents:
   - *Document Extraction Agent* (PyMuPDF & Tesseract OCR)
   - *Policy Validation Agent* (RAG coverage & clause limits)
   - *Evidence Verification Agent* (Cross-document consistency)
   - *Anomaly Detection Agent* (Rule engine & Isolation Forest ML)
   - *Risk Assessment Agent* (Explainable risk scoring)
2. **Infrastructure vs. AI Root Cause Attribution:** Instantly determine whether a slow claim review was caused by database query latency or an upstream AI processing bottleneck.
3. **Continuous Health Probing:** The `/health` endpoint actively checks FastAPI responsiveness, PostgreSQL query execution (`SELECT 1`), database roundtrip latency in milliseconds, and service uptime.

---

## 5. What Prometheus and Grafana Do

### Prometheus (Metrics Aggregation)
Prometheus operates on a **pull model**. Every 5 seconds, Prometheus sends an HTTP GET request to `http://backend:8000/metrics`.
- **Pure ASGI Metrics Middleware:** Implemented in [metrics.py](file:///C:/Intern/ClaimGuard%20AI/backend/app/core/metrics.py) as an asynchronous ASGI middleware (`PrometheusMetricsMiddleware`). It intercepts all incoming requests, computes response latency, captures status codes, and increments Prometheus counters with zero overhead.
- **Thread-Safe Metrics Registry:** Uses the official `prometheus_client` library to store thread-safe counters, gauges, and histograms.

### Grafana (Visual Dashboarding)
Grafana queries Prometheus using **PromQL (Prometheus Query Language)** and renders real-time visual charts:
- **Zero-Touch Provisioning:** Dashboards and datasources are mounted via configuration files (`datasource.yml`, `dashboards.yml`, and `claimguard_overview.json`). When Grafana starts, the complete dashboard is instantly ready with no manual setup.

---

## 6. What Agent Execution Monitoring Means

### Metric Declarations:
| Metric Name | Type | Labels | Purpose |
| :--- | :--- | :--- | :--- |
| `claimguard_agent_executions_total` | Counter | `agent_name`, `status` (`success`/`failed`) | Tracks total runs and failure frequencies per agent. |
| `claimguard_agent_execution_duration_seconds` | Histogram | `agent_name` | Measures latency distribution (p50, p90, p99) per agent. |
| `claimguard_agent_errors_total` | Counter | `agent_name`, `error_type` | Isolates specific exceptions (e.g., OCR error, RAG timeout). |
| `claimguard_http_requests_total` | Counter | `method`, `endpoint`, `status_code` | Measures API traffic across customer and employee portals. |
| `claimguard_http_failures_total` | Counter | `method`, `endpoint`, `status_code` | Identifies 4xx client errors and 5xx server faults. |
| `claimguard_http_request_duration_seconds` | Histogram | `method`, `endpoint` | End-to-end HTTP request processing latency. |
| `claimguard_db_connection_status` | Gauge | None | 1.0 = Connected, 0.0 = Down. |
| `claimguard_db_query_latency_seconds` | Histogram | None | Measures database roundtrip ping latency in seconds. |

### How Agent Telemetry is Recorded
In [nodes.py](file:///C:/Intern/ClaimGuard%20AI/backend/app/workflows/nodes.py), every LangGraph agent execution is wrapped in a timing block:
```python
start_time = time.time()
try:
    # Execute Agent Logic (e.g., Policy Validation)
    result = policy_agent.validate(...)
    duration = time.time() - start_time
    record_agent_metrics("Policy Validation Agent", status="success", duration_sec=duration)
except Exception as e:
    duration = time.time() - start_time
    record_agent_metrics("Policy Validation Agent", status="failed", duration_sec=duration, error_type=type(e).__name__)
    raise
```
Additionally, every run is recorded in the PostgreSQL `agent_runs` table, providing dual observability: real-time in Prometheus and historical in the relational database.

---

## 7. What SecOps Means in Claims Processing

Insurance claims platforms process highly sensitive data, including government IDs, vehicle registration numbers, police First Information Reports (FIRs), medical expenses, and bank account information.

**SecOps (Security Operations) enforces defense-in-depth principles:**
1. **Broken Object-Level Authorization (BOLA/IDOR) Mitigation:** Prevents authenticated customers from viewing or modifying claims submitted by other users.
2. **File Upload Security:** Prevents remote code execution (RCE) and path traversal attacks via uploaded attachments.
3. **Credential Isolation:** Ensures zero hardcoded API keys or passwords in the source repository.
4. **Automated Supply Chain Auditing:** Continuously tests third-party packages for unpatched vulnerabilities via `pip-audit`.

---

## 8. How Role-Based Access Control (RBAC) Protects Customer Data

ClaimGuard AI enforces a strict role hierarchy:
- **`customer`**: External policyholders submitting and tracking their own claims.
- **`officer`**: Internal claims adjusters reviewing claims, assigning complexity, and approving payouts.
- **`investigator`**: Specialized fraud detection analysts investigating anomalies and red flags.
- **`admin`**: System administrators managing user accounts and system configuration.

### Security Boundaries Enforced:
| Endpoint / Resource | Customer Role | Officer / Investigator / Admin | Security Rule |
| :--- | :--- | :--- | :--- |
| `GET /api/claims/{id}` | Access granted **only if** `created_by_id == user.id` or `contact_email == user.email` | Granted for all claims | **403 Forbidden** if accessing another customer's claim |
| `PUT /api/claims/{id}` | Restricted to basic fields on own claim; cannot alter claim `status` | Full modification access | **403 Forbidden** on status tampering or cross-user edits |
| `DELETE /api/claims/{id}` | **Blocked (403 Forbidden)** | Allowed (Admin / Officer) | Customers cannot delete audit trails |
| `GET /api/documents/{id}` | Access granted **only if** document belongs to customer's own claim | Full access | **403 Forbidden** on cross-claim document exfiltration |
| `DELETE /api/documents/{id}`| Allowed **only on own claim** before investigation begins | Full access | Customers cannot delete evidence during investigation |
| `POST /api/investigation/...`| **Blocked (403 Forbidden)** | Allowed | Customers cannot trigger or manipulate AI investigation |
| `GET /api/claims/{id}/complexity` | **Blocked (403 Forbidden)** | Allowed | Internal triage logic is hidden from external customers |
| `GET /api/claims/{id}/anomaly-analysis` | **Blocked (403 Forbidden)** | Allowed | Fraud scoring logic is hidden to prevent gaming the system |

### File Upload Protection in `documents.py`:
- **Extension Whitelist:** Only `.pdf`, `.png`, `.jpg`, `.jpeg`, `.tiff`, and `.bmp` are allowed. Executable formats (`.exe`, `.sh`, `.bat`, `.py`, `.js`, `.php`) are rejected immediately with HTTP 400.
- **Path Traversal Sanitization:** Uses `sanitize_filename` (`re.sub(r"[^a-zA-Z0-9_\.-]", "_", base)`) and prepends a unique UUID (`uuid4().hex`) to prevent directory traversal attacks (e.g., `../../etc/passwd`).
- **File Size Cap:** Enforces a maximum upload size of **25MB** (`MAX_FILE_SIZE_MB`), rejecting oversized payloads that could cause denial-of-service (DoS) memory exhaustion.

---

## 9. How to Start and Stop the Services

### Option A: Running with Docker Compose (Recommended for Full Stack)

#### 1. Start All Services in Detached Mode:
```bash
docker compose up -d
```

#### 2. Check Service Health & Status:
```bash
docker compose ps
```
*Expected output:*
```text
NAME                     IMAGE                    COMMAND                  SERVICE      STATUS
claimguard-backend       claimguard-ai-backend    "uvicorn app.main:ap…"   backend      running (healthy)
claimguard-frontend      claimguard-ai-frontend   "/docker-entrypoint.…"   frontend     running
claimguard-postgres      postgres:16-alpine       "docker-entrypoint.s…"   db           running (healthy)
claimguard-prometheus    prom/prometheus:v2.50.1  "/bin/prometheus --c…"   prometheus   running
claimguard-grafana       grafana/grafana:10.3.3   "/run.sh"                grafana      running
```

#### 3. View Live Service Logs:
```bash
# View backend logs
docker compose logs -f backend

# View agent execution logs
docker compose logs -f backend | grep -i "Agent"

# View Prometheus scraping logs
docker compose logs -f prometheus
```

#### 4. Stop All Services:
```bash
# Stop containers while preserving database volume
docker compose down

# Stop containers and remove volumes (clean reset)
docker compose down -v
```

---

### Option B: Running Locally for Development

#### 1. Start Backend:
```bash
cd backend
# With virtual environment activated:
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

#### 2. Start Frontend:
```bash
cd frontend
npm run dev
```

---

## 10. How to Access and Use the Grafana Dashboard

Once Docker Compose is running, access the services using the following URLs:

| Service | Host URL | Default Credentials | Description |
| :--- | :--- | :--- | :--- |
| **ClaimGuard Web App** | `http://localhost:3000` | N/A | React Customer & Employee Portals |
| **FastAPI Swagger Docs** | `http://localhost:8000/docs` | N/A | Interactive API documentation |
| **FastAPI Health Check** | `http://localhost:8000/health` | N/A | JSON service health & DB latency |
| **Prometheus Raw Metrics** | `http://localhost:8000/metrics` | N/A | Raw Prometheus metrics exposition |
| **Prometheus Web UI** | `http://localhost:9090` | N/A | PromQL query console & target status |
| **Grafana Dashboard** | `http://localhost:3001` | **User:** `admin`<br>**Pass:** `admin` | Pre-configured observability dashboard |

### Grafana Dashboard Walkthrough (`ClaimGuard AI - System & Agent Observability`):
Upon opening `http://localhost:3001`, navigate to **Dashboards ➔ ClaimGuard AI - System & Agent Observability**. The dashboard displays **9 real-time panels**:

1. **Backend Health Status (Stat Panel):** Displays green "UP" (1) if the FastAPI application is operational.
2. **PostgreSQL DB Connection (Stat Panel):** Displays database connectivity status (`claimguard_db_connection_status`).
3. **Database Query Latency (Gauge Panel):** Real-time millisecond latency for PostgreSQL roundtrips.
4. **Total API Requests (Time Series):** Graph of inbound HTTP requests partitioned by endpoint and HTTP method.
5. **HTTP Error Rate (Time Series):** Highlights any HTTP 4xx or 5xx client/server errors.
6. **API Response Latency p95 (Time Series):** 95th percentile HTTP latency curve.
7. **Agent Executions by Status (Bar Chart):** Invocations partitioned by agent name (`success` vs `failed`).
8. **Agent Execution Duration (Time Series):** Processing duration curves for all 5 AI agents.
9. **Agent Failures & Exceptions (Table Panel):** Real-time list of failed agent runs with exact error types.

---

## 11. How to Test Each Implemented Feature

### Test 1: Run the Dedicated DevOps & SecOps Test Suite
Run the 7 automated unit and integration tests specifically written for this implementation:
```bash
python -m pytest backend/tests/test_devops_secops.py -v
```
*Tests verified:*
- `test_01_health_monitoring_endpoint`: Verifies `/health` returns service uptime, DB status, and latency.
- `test_02_prometheus_metrics_generation`: Verifies `/metrics` returns Prometheus formatted text.
- `test_03_agent_execution_monitoring_instrumentation`: Verifies agent metric recording.
- `test_04_secops_customer_claim_isolation`: Verifies customers receive HTTP 403 on other users' claims.
- `test_05_secops_customer_internal_investigation_restricted`: Verifies internal endpoints are blocked.
- `test_06_secops_document_access_isolation`: Verifies customers cannot access other users' documents.
- `test_07_secops_file_upload_validation`: Verifies file extension whitelisting and path traversal protection.

---

### Test 2: Run Full Regression Test Suite (47 Tests)
Verify that all existing and new features pass without conflicts:
```bash
python -m pytest backend/tests -v
```
*Output: `47 passed in ~1.3s`*

---

### Test 3: Manual Health Check Verification via cURL / Browser
Test the `/health` endpoint:
```bash
curl http://localhost:8000/health
```
*Expected JSON response:*
```json
{
  "status": "healthy",
  "service": "ClaimGuard AI",
  "version": "2.0.0",
  "database": {
    "status": "connected",
    "latency_ms": 1.42
  },
  "uptime_seconds": 128.5
}
```

---

### Test 4: Verify Prometheus Metrics Exposition
Check that the Prometheus endpoint exports application metrics:
```bash
curl http://localhost:8000/metrics | grep claimguard_
```
*Expected output snippet:*
```text
# HELP claimguard_http_requests_total Total HTTP requests received by ClaimGuard AI
# TYPE claimguard_http_requests_total counter
claimguard_http_requests_total{endpoint="/health",method="GET",status_code="200"} 1.0
# HELP claimguard_agent_executions_total Total execution attempts by AI agent and execution status
# TYPE claimguard_agent_executions_total counter
claimguard_agent_executions_total{agent_name="Policy Validation Agent",status="success"} 1.0
# HELP claimguard_db_connection_status Current connection status to the database (1 = connected, 0 = disconnected)
# TYPE claimguard_db_connection_status gauge
claimguard_db_connection_status 1.0
```

---

### Test 5: Verify Dependency Security Audit (`pip-audit`)
Execute the vulnerability scan locally:
```bash
python -m pip_audit --desc
```
Cross-references all installed packages against known security vulnerabilities.

---

## 12. Technical Interview Q&A for ValueMomentum & InsurTech Roles

### Q1: Why did you implement AIOps monitoring specifically for the AI agents instead of relying on standard HTTP logging?
> **Answer:** Standard HTTP logging only tells you if the outer API endpoint returned HTTP 200. In a multi-agent system like ClaimGuard AI, five agents run sequentially (Extraction, Policy Validation, Evidence Verification, Anomaly Detection, Risk Assessment). An agent could experience high latency due to a slow OCR scan or LLM rate limits without failing the outer HTTP call immediately. By instrumenting each agent individually with Prometheus counters and histograms, we gain fine-grained observability into per-agent bottlenecks and failure distributions, allowing us to isolate AI issues from standard infrastructure failures.

---

### Q2: How does ClaimGuard AI prevent Broken Object-Level Authorization (BOLA / IDOR)?
> **Answer:** We implemented strict Role-Based Access Control (RBAC) at the service and route layer using FastAPI's dependency injection system (`get_current_user`). When a user with the `customer` role requests a claim or its documents, the system validates that the claim's `created_by_id` matches the user's ID or that the claim's `contact_email` matches their verified email. If an authenticated user attempts to access, modify, or delete a claim belonging to someone else, the API immediately throws an `HTTP 403 Forbidden` error. Furthermore, internal investigative endpoints (complexity analysis, anomaly score explanations, and manual risk triggers) are completely restricted from customer accounts.

---

### Q3: Why did you choose a pure ASGI middleware for Prometheus metrics rather than Starlette's `BaseHTTPMiddleware`?
> **Answer:** Starlette's `BaseHTTPMiddleware` wraps requests in a Python generator that has documented concurrency overhead, potential memory leaks, and can cause context variable deadlocks during high-concurrency async operations. By implementing a pure ASGI middleware (`__call__(self, scope, receive, send)`), we intercept the raw ASGI HTTP events directly with sub-millisecond overhead, capturing status codes and response latencies without blocking the event loop.

---

### Q4: How does your Docker multi-stage build improve security and efficiency for the React frontend?
> **Answer:** In a single-stage build, the final container image retains Node.js, `npm`, all development dependencies (`devDependencies`), and raw source code, resulting in an image size of 800MB+ with a large security attack surface. By utilizing a multi-stage Docker build, Stage 1 (Node.js 20) compiles the TypeScript application into static production assets, and Stage 2 copies only those minified static files into an unprivileged Nginx Alpine container (~25MB). This eliminates development tooling from production, reduces vulnerabilities, and allows Nginx to serve static assets with optimal caching and compression.

---

### Q5: How do Docker Compose health checks prevent race conditions during startup?
> **Answer:** When starting a multi-container application, the backend container might start before PostgreSQL is ready to accept socket connections, causing application startup crashes. In `docker-compose.yml`, we define a health check on the `db` service using `pg_isready`. The backend service defines `depends_on` with `condition: service_healthy`. Docker Compose guarantees that the FastAPI backend only starts after PostgreSQL has successfully passed its readiness probe.

---

### Q6: How does ClaimGuard AI protect against malicious document uploads?
> **Answer:** File uploads are protected by a three-layer defense:
> 1. **Extension Whitelist:** Files are checked against an explicit set of safe extensions (`.pdf`, `.png`, `.jpg`, `.jpeg`, `.tiff`, `.bmp`). Executables and scripts are blocked.
> 2. **Path Traversal Sanitization:** Filenames are sanitized with regex to remove directory traversal characters (`../`, `..\`) and prefixed with a cryptographically random UUID (`uuid4().hex`) so no uploaded file can overwrite system files.
> 3. **File Size Enforcement:** Payloads exceeding 25MB are rejected immediately to prevent disk and memory exhaustion.

---

*Authored for the ClaimGuard AI Engineering Portfolio & ValueMomentum Technical Evaluation.*
