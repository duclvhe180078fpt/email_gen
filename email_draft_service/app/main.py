from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api import templates, drafts
from app.db.session import engine
from app.models.models import Base

# Automatically create tables for the prototype demo
Base.metadata.create_all(bind=engine)

# Seed database with starter library of templates
from app.db.session import SessionLocal
from app.models.models import EmailTemplate

def seed_db():
    db = SessionLocal()
    try:
        if db.query(EmailTemplate).count() == 0:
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
    finally:
        db.close()

seed_db()

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json"
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(
    templates.router,
    prefix=f"{settings.API_V1_STR}/templates",
    tags=["templates"]
)
app.include_router(
    drafts.router,
    prefix=f"{settings.API_V1_STR}/drafts",
    tags=["drafts"]
)

@app.get("/")
def root():
    return {
        "message": "Welcome to the Email Draft Generation Service API",
        "docs_url": "/docs"
    }

@app.get("/health")
def health_check():
    return {"status": "healthy"}
