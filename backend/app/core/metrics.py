import time
import re
from typing import Callable
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from prometheus_client import (
    Counter,
    Histogram,
    Gauge,
    generate_latest,
    CONTENT_TYPE_LATEST
)

# 1. API Monitoring Metrics
http_requests_total = Counter(
    "claimguard_http_requests_total",
    "Total HTTP requests received by ClaimGuard AI",
    ["method", "endpoint", "status_code"]
)

http_request_duration_seconds = Histogram(
    "claimguard_http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "endpoint"],
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0]
)

http_failures_total = Counter(
    "claimguard_http_failures_total",
    "Total failed HTTP requests (HTTP status >= 400)",
    ["method", "endpoint", "status_code"]
)

# 2. Agent Execution Monitoring Metrics (AIOps)
agent_executions_total = Counter(
    "claimguard_agent_executions_total",
    "Total executions of the 5 LangGraph AI agents",
    ["agent_name", "status"]
)

agent_execution_duration_seconds = Histogram(
    "claimguard_agent_execution_duration_seconds",
    "AI agent execution duration in seconds",
    ["agent_name"],
    buckets=[0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 20.0]
)

agent_errors_total = Counter(
    "claimguard_agent_errors_total",
    "Total failures encountered during AI agent execution",
    ["agent_name"]
)

# 3. Infrastructure & Database Health Metrics
db_connection_status = Gauge(
    "claimguard_db_connection_status",
    "PostgreSQL / SQLite database connectivity status (1 = connected, 0 = disconnected)"
)

db_query_latency_seconds = Gauge(
    "claimguard_db_query_latency_seconds",
    "Database health check query latency in seconds"
)

# Helper to normalize endpoint paths to prevent high Prometheus label cardinality
# e.g., /api/claims/15 -> /api/claims/{id}
def normalize_path(path: str) -> str:
    cleaned = re.sub(r"/\d+", "/{id}", path)
    cleaned = re.sub(r"/CLM-\d{4}-[A-Z0-9]+", "/{claim_number}", cleaned)
    return cleaned

class PrometheusMetricsMiddleware:
    """
    Pure ASGI Middleware for low-overhead, non-blocking Prometheus metrics tracking.
    Avoids Starlette BaseHTTPMiddleware concurrency deadlocks in TestClient.
    """
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        if path in ["/metrics", "/favicon.ico"]:
            await self.app(scope, receive, send)
            return

        method = scope.get("method", "GET")
        endpoint = normalize_path(path)
        start_time = time.time()
        status_code = [200]

        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                status_code[0] = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            duration = time.time() - start_time
            code_str = str(status_code[0])
            http_requests_total.labels(method=method, endpoint=endpoint, status_code=code_str).inc()
            http_request_duration_seconds.labels(method=method, endpoint=endpoint).observe(duration)
            if status_code[0] >= 400:
                http_failures_total.labels(method=method, endpoint=endpoint, status_code=code_str).inc()

def get_prometheus_metrics_response() -> Response:
    """Returns the latest Prometheus metrics in text format."""
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )
