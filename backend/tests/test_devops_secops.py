import os
import pytest
from datetime import date
from fastapi import Response, HTTPException

from app.main import health_check, metrics
from app.api.routes import claims, documents, investigation
from app.schemas.claim import ClaimUpdate
from app.models.claim import Claim
from app.models.document import Document
from app.core.metrics import (
    http_requests_total,
    http_failures_total,
    agent_executions_total,
    agent_execution_duration_seconds,
    agent_errors_total,
    db_connection_status
)
from app.workflows.nodes import (
    document_extraction_node,
    record_agent_metrics
)

def test_01_health_monitoring_endpoint(db_session):
    """AIOps: Verifies that /health reports FastAPI status, DB connectivity, query latency, and uptime."""
    res = Response()
    data = health_check(response=res, db=db_session)
    assert res.status_code == 200
    assert data["status"] == "healthy"
    assert data["service"] == "ClaimGuard AI"
    assert "database" in data
    assert data["database"]["status"] == "connected"
    assert "latency_ms" in data["database"]
    assert "uptime_seconds" in data

def test_02_prometheus_metrics_generation():
    """AIOps: Verifies that Prometheus metrics exposition endpoint returns properly formatted metrics."""
    # Increment metric to guarantee presence in output
    http_requests_total.labels(method="GET", endpoint="/health", status_code="200").inc()
    db_connection_status.set(1)

    resp = metrics()
    assert isinstance(resp, Response)
    text = resp.body.decode("utf-8")

    assert "claimguard_http_requests_total" in text
    assert "claimguard_db_connection_status 1.0" in text
    assert "claimguard_agent_executions_total" in text

def test_03_agent_execution_monitoring_instrumentation(db_session):
    """AIOps: Verifies agent execution monitoring captures agent name, execution status, and latency."""
    agent_name = "Policy Validation Agent"
    record_agent_metrics(agent_name=agent_name, status="success", duration_sec=0.145)

    resp = metrics()
    text = resp.body.decode("utf-8")
    assert f'claimguard_agent_executions_total{{agent_name="{agent_name}",status="success"}} 1.0' in text
    assert f'claimguard_agent_execution_duration_seconds_count{{agent_name="{agent_name}"}} 1.0' in text

def test_04_secops_customer_claim_isolation(db_session, test_customer, test_officer):
    """SecOps: Customer RBAC isolation ensures customers cannot access, modify, or delete another user's claim."""
    officer_claim = Claim(
        claim_number="CLM-SEC-OFF-01",
        category="motor",
        customer_name="Internal Officer Claim",
        policy_number="POL-OFF-001",
        claim_amount=150000.0,
        incident_date=date(2026, 11, 1),
        incident_description="Test internal claim incident description",
        status="submitted",
        created_by_id=test_officer.id,
        contact_email="officer@claimguard.ai"
    )
    db_session.add(officer_claim)
    db_session.commit()
    db_session.refresh(officer_claim)

    # 1. Customer GET on another user's claim -> 403 Forbidden
    with pytest.raises(HTTPException) as exc1:
        claims.get_claim(claim_id=officer_claim.id, db=db_session, current_user=test_customer)
    assert exc1.value.status_code == 403
    assert "access" in exc1.value.detail.lower()

    # 2. Customer PUT on another user's claim -> 403 Forbidden
    update_data = ClaimUpdate(incident_location="Attacker Modified")
    with pytest.raises(HTTPException) as exc2:
        claims.update_claim(claim_id=officer_claim.id, claim_update=update_data, db=db_session, current_user=test_customer)
    assert exc2.value.status_code == 403

    # 3. Customer DELETE on any claim -> 403 Forbidden (restricted to employee/admin)
    with pytest.raises(HTTPException) as exc3:
        claims.delete_claim(claim_id=officer_claim.id, db=db_session, current_user=test_customer)
    assert exc3.value.status_code == 403

def test_05_secops_customer_internal_investigation_restricted(db_session, test_customer):
    """SecOps: Verifies that internal investigative operations are strictly restricted from the customer role."""
    with pytest.raises(HTTPException) as exc_inv:
        investigation.trigger_investigation(claim_id=1, db=db_session, current_user=test_customer)
    assert exc_inv.value.status_code == 403

    with pytest.raises(HTTPException) as exc_comp:
        claims.get_claim_complexity(claim_id=1, db=db_session, current_user=test_customer)
    assert exc_comp.value.status_code == 403

    with pytest.raises(HTTPException) as exc_risk:
        investigation.get_risk_assessment(claim_id=1, db=db_session, current_user=test_customer)
    assert exc_risk.value.status_code == 403

def test_06_secops_document_access_isolation(db_session, test_customer, test_officer):
    """SecOps: Verifies that customers cannot inspect or delete documents belonging to another user's claim."""
    priv_claim = Claim(
        claim_number="CLM-PRIV-DOC-01",
        category="property",
        customer_name="Confidential Account",
        policy_number="POL-PRIV-99",
        claim_amount=500000.0,
        incident_date=date(2026, 11, 1),
        incident_description="Test confidential document claim description",
        status="submitted",
        created_by_id=test_officer.id,
        contact_email="officer@claimguard.ai"
    )
    db_session.add(priv_claim)
    db_session.commit()
    db_session.refresh(priv_claim)

    doc = Document(
        claim_id=priv_claim.id,
        document_type="policy",
        original_filename="confidential_schedule.pdf",
        stored_filename="confidential_schedule.pdf",
        file_path="./uploads/confidential_schedule.pdf",
        file_size=2048,
        mime_type="application/pdf"
    )
    db_session.add(doc)
    db_session.commit()
    db_session.refresh(doc)

    # 1. Customer tries to view another user's document -> 403 Forbidden
    with pytest.raises(HTTPException) as exc_get:
        documents.get_document(document_id=doc.id, db=db_session, current_user=test_customer)
    assert exc_get.value.status_code == 403

    # 2. Customer tries to delete another user's document -> 403 Forbidden
    with pytest.raises(HTTPException) as exc_del:
        documents.delete_document(document_id=doc.id, db=db_session, current_user=test_customer)
    assert exc_del.value.status_code == 403

def test_07_secops_file_upload_validation():
    """SecOps: Verifies upload security validations (extension whitelist and path traversal sanitization)."""
    from app.utils.file_utils import validate_file_extension, sanitize_filename

    # Allowed extensions
    assert validate_file_extension("claim_form.pdf") is True
    assert validate_file_extension("receipt.PNG") is True
    assert validate_file_extension("photo.jpeg") is True

    # Blocked dangerous extensions
    assert validate_file_extension("exploit.exe") is False
    assert validate_file_extension("script.sh") is False
    assert validate_file_extension("payload.py") is False
    assert validate_file_extension("macro.xlsm") is False

    # Path traversal sanitization
    sanitized = sanitize_filename("../../../etc/passwd")
    assert ".." not in sanitized
    assert "/" not in sanitized

