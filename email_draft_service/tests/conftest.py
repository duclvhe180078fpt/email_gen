import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.db.session import get_db
from app.models.models import Base, EmailTemplate
from app.core.config import settings

# Disable real API requests during testing
settings.AI_API_KEY = None

# Setup file-based SQLite for testing to avoid :memory: connection-isolation issues
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_email_gen.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(name="db_session")
def fixture_db_session():
    # Make sure we start clean
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    
    # Seed the test database with the same starter library for testing
    starter_templates = [
        EmailTemplate(
            name="follow_up",
            category="general",
            subject_template="Following up on {{topic}}",
            body_template="Hi {{name}},\n\nI wanted to follow up on our discussion regarding {{topic}}. Let me know if you have any updates.\n\nBest regards,\n{{sender}}",
            required_vars=["name", "topic", "sender"],
            tone="professional"
        ),
        EmailTemplate(
            name="meeting_request",
            category="sales",
            subject_template="Meeting request: {{topic}}",
            body_template="Hi {{name}},\n\nI would like to schedule a brief call/meeting to discuss {{topic}}. Are you available on {{date_time}}?\n\nBest,\n{{sender}}",
            required_vars=["name", "topic", "date_time", "sender"],
            tone="professional"
        ),
        EmailTemplate(
            name="thank_you",
            category="general",
            subject_template="Thank you, {{name}}",
            body_template="Hi {{name}},\n\nThank you so much for {{reason}}. I really appreciate your support.\n\nWarmly,\n{{sender}}",
            required_vars=["name", "reason", "sender"],
            tone="friendly"
        ),
        EmailTemplate(
            name="delay_notice",
            category="support",
            subject_template="Apology for delay regarding {{issue}}",
            body_template="Hi {{name}},\n\nI am writing to apologize for the delay regarding {{issue}}. We are working hard to resolve this and will update you by {{eta}}.\n\nThank you for your patience,\n{{sender}}",
            required_vars=["name", "issue", "eta", "sender"],
            tone="concise"
        )
    ]
    db.add_all(starter_templates)
    db.commit()
    
    try:
        yield db
    finally:
        db.close()
        # Drop tables to isolate tests
        Base.metadata.drop_all(bind=engine)
        # Try to delete the test file
        try:
            if os.path.exists("./test_email_gen.db"):
                os.remove("./test_email_gen.db")
        except Exception:
            pass

@pytest.fixture(name="client")
def fixture_client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
            
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
