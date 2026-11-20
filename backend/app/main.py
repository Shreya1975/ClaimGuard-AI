import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.database.session import engine, Base, SessionLocal
from app.models import User, Claim, Policy, Document, ExtractedField, AgentRun, AgentFinding, RiskAssessment, InvestigationReport, ReviewDecision, AuditLog
from app.core.security import get_password_hash
from app.utils.logger import logger

# Import API routes
from app.api.routes import auth, claims, documents, investigation, review, dashboard, audit

def seed_default_users():
    """Seeds initial demonstration user accounts if not present."""
    db = SessionLocal()
    try:
        if db.query(User).count() == 0:
            logger.info("Seeding default demo users (officer, investigator, admin)...")
            demo_users = [
                User(
                    email="officer@claimguard.ai",
                    hashed_password=get_password_hash("Officer@123"),
                    full_name="Sarah Jenkins (Claims Officer)",
                    role="officer"
                ),
                User(
                    email="investigator@claimguard.ai",
                    hashed_password=get_password_hash("Investigator@123"),
                    full_name="David Vance (Senior SIU Investigator)",
                    role="investigator"
                ),
                User(
                    email="admin@claimguard.ai",
                    hashed_password=get_password_hash("Admin@123"),
                    full_name="System Administrator",
                    role="admin"
                )
            ]
            db.add_all(demo_users)
            db.commit()
            logger.info("Default demonstration accounts successfully seeded.")
    except Exception as e:
        logger.error(f"Error seeding demo users: {e}")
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

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(auth.router, prefix="/api")
app.include_router(claims.router, prefix="/api")
app.include_router(documents.router, prefix="/api")
app.include_router(investigation.router, prefix="/api")
app.include_router(review.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
app.include_router(audit.router, prefix="/api")

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "environment": settings.ENVIRONMENT
    }

@app.get("/")
def root():
    return {
        "message": f"Welcome to {settings.APP_NAME} - Multi-Agent Claims Investigation API",
        "documentation": "/docs"
    }
