import os
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import engine, Base, SessionLocal, get_db
from app.models import User, Claim, Policy, Document, ExtractedField, AgentRun, AgentFinding, RiskAssessment, InvestigationReport, ReviewDecision, AuditLog
from app.core.security import get_password_hash
from app.core.metrics import (
    PrometheusMetricsMiddleware,
    get_prometheus_metrics_response,
    db_connection_status,
    db_query_latency_seconds
)
from app.utils.logger import logger

# Import API routes
from app.api.routes import auth, claims, documents, investigation, review, dashboard, audit

APP_START_TIME = time.time()

def seed_default_users():
    """Seeds initial demonstration user accounts if not present."""
    db = SessionLocal()
    try:
        # Check and seed employee accounts
        if db.query(User).filter(User.email == "officer@claimguard.ai").first() is None:
            logger.info("Seeding Claims Officer account...")
            db.add(User(
                email="officer@claimguard.ai",
                hashed_password=get_password_hash("Officer@123"),
                full_name="Sarah Jenkins (Claims Officer)",
                role="officer"
            ))
        if db.query(User).filter(User.email == "investigator@claimguard.ai").first() is None:
            logger.info("Seeding SIU Investigator account...")
            db.add(User(
                email="investigator@claimguard.ai",
                hashed_password=get_password_hash("Investigator@123"),
                full_name="David Vance (Senior SIU Investigator)",
                role="investigator"
            ))
        if db.query(User).filter(User.email == "admin@claimguard.ai").first() is None:
            logger.info("Seeding Admin account...")
            db.add(User(
                email="admin@claimguard.ai",
                hashed_password=get_password_hash("Admin@123"),
                full_name="System Administrator",
                role="admin"
            ))
        
        # Seed Customer account
        customer = db.query(User).filter(User.email == "customer@claimguard.ai").first()
        if customer is None:
            logger.info("Seeding Policyholder Customer account...")
            customer = User(
                email="customer@claimguard.ai",
                hashed_password=get_password_hash("Customer@123"),
                full_name="Rajesh Kumar (Policyholder)",
                role="customer"
            )
            db.add(customer)
            db.commit()
            db.refresh(customer)
            
            # Associate Rajesh Kumar's demo claim with this customer
            demo_claim = db.query(Claim).filter(Claim.customer_name == "Rajesh Kumar").first()
            if demo_claim:
                demo_claim.contact_email = "customer@claimguard.ai"
                demo_claim.created_by_id = customer.id
                db.commit()
        else:
            db.commit()
            
        logger.info("Demonstration accounts check and seed complete.")
    except Exception as e:
        logger.error(f"Error seeding demo users: {e}")
        db.rollback()
    finally:
        db.close()

@asynccontextmanager
async def lifespan(app: FastAPI):
    if os.getenv("ENVIRONMENT") != "test":
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        os.makedirs(settings.FAISS_INDEX_DIR, exist_ok=True)
        logger.info("Creating database tables if not present...")
        Base.metadata.create_all(bind=engine)
        seed_default_users()
    yield
    # Shutdown
    logger.info("ClaimGuard AI API shutting down...")

app = FastAPI(
    title=settings.APP_NAME,
    description="Explainable Multi-Agent Insurance Claims Investigation and Risk Assessment Platform",
    version="1.0.0",
    lifespan=lifespan
)

# Middleware (CORS + Prometheus Metrics)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(PrometheusMetricsMiddleware)

# Include Routers
app.include_router(auth.router, prefix="/api")
app.include_router(claims.router, prefix="/api")
app.include_router(documents.router, prefix="/api")
app.include_router(investigation.router, prefix="/api")
app.include_router(review.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
app.include_router(audit.router, prefix="/api")

@app.get("/health", tags=["Monitoring"])
def health_check(response: Response, db: Session = Depends(get_db)):
    """
    Comprehensive health check:
    - FastAPI process status
    - PostgreSQL/SQLite database connectivity & ping latency
    - Service uptime
    """
    start = time.time()
    db_status = "connected"
    db_engine = "database"
    db_error = None

    try:
        db.execute(text("SELECT 1"))
        latency = time.time() - start
        db_connection_status.set(1)
        db_query_latency_seconds.set(latency)
        bind = db.get_bind()
        db_engine = bind.name if bind else "database"
    except Exception as e:
        latency = time.time() - start
        db_status = "disconnected"
        db_error = str(e)
        db_connection_status.set(0)
        db_query_latency_seconds.set(latency)
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    is_healthy = db_status == "connected"
    return {
        "status": "healthy" if is_healthy else "degraded",
        "service": settings.APP_NAME,
        "version": "1.0.0",
        "environment": settings.ENVIRONMENT,
        "database": {
            "status": db_status,
            "engine": db_engine,
            "latency_ms": round(latency * 1000, 2),
            "error": db_error if db_error else None
        },
        "uptime_seconds": round(time.time() - APP_START_TIME, 1)
    }

@app.get("/metrics", tags=["Monitoring"])
def metrics():
    """Exposes Prometheus metrics for Prometheus server scraping."""
    return get_prometheus_metrics_response()

@app.get("/")
def root():
    return {
        "message": f"Welcome to {settings.APP_NAME} - Multi-Agent Claims Investigation API",
        "documentation": "/docs",
        "health": "/health",
        "metrics": "/metrics"
    }
