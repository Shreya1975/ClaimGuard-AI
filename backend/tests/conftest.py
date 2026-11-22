import os
import sys
import pytest

os.environ["ENVIRONMENT"] = "test"
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Add backend directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.database.session import Base, get_db
from app.main import app
from app.models import User, Claim, Document, Policy, ExtractedField, AgentFinding, AgentRun, RiskAssessment, InvestigationReport, ReviewDecision, AuditLog
from app.core.security import get_password_hash, create_access_token

TEST_DATABASE_URL = "sqlite:///./test_claimguard.db"

engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    if os.path.exists("./test_claimguard.db"):
        try:
            os.remove("./test_claimguard.db")
        except Exception:
            pass

@pytest.fixture
def db_session():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()

@pytest.fixture(autouse=True)
def override_db(db_session):
    def _override_get_db():
        try:
            yield db_session
        finally:
            pass
    app.dependency_overrides[get_db] = _override_get_db
    yield
    app.dependency_overrides.clear()

@pytest.fixture
def test_officer(db_session):
    user = db_session.query(User).filter(User.email == "test_officer@claimguard.ai").first()
    if not user:
        user = User(
            email="test_officer@claimguard.ai",
            hashed_password=get_password_hash("TestPass@123"),
            full_name="Officer Jane",
            role="officer"
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)
    return user

@pytest.fixture
def test_customer(db_session):
    user = db_session.query(User).filter(User.email == "test_customer@claimguard.ai").first()
    if not user:
        user = User(
            email="test_customer@claimguard.ai",
            hashed_password=get_password_hash("CustPass@123"),
            full_name="Rajesh Kumar",
            role="customer"
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)
    return user

@pytest.fixture
def auth_headers(test_officer):
    token = create_access_token(subject=test_officer.id, role=test_officer.role)
    return {"Authorization": f"Bearer {token}"}
