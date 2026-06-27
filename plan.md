Architecture overview
Client apps (CRM, support tool, Slack bot, etc.)
        │
        ▼
   FastAPI service
   ├── /templates    → CRUD for template management
   ├── /drafts        → generate draft (template OR AI mode)
   ├── /drafts/{id}   → retrieve/edit a saved draft
   └── /health, /auth
        │
        ├── Template engine (Jinja2) — fills static templates with variables
        ├── AI engine (Claude API) — generates custom drafts from a brief
        └── Storage (Postgres) — templates, drafts, usage logs
The key design decision: one /drafts endpoint with a mode field (template or ai), so callers don't need to know which engine ran under the hood — just request a draft and get one back.
Tech stack

Framework: FastAPI (async, auto OpenAPI docs, good for an API-first product)
Templates: Jinja2 for the templating language itself
AI generation: Anthropic API (Claude) for the free-form/custom cases
DB: PostgreSQL via SQLAlchemy + Alembic for migrations
Validation: Pydantic models (FastAPI's native fit)
Auth: API key per client (simple, since this is service-to-service)
Background jobs (optional, for batch generation): Celery + Redis, or just async endpoints if volume is low
Deployment: Docker container, behind Uvicorn/Gunicorn

Data models
pythonclass EmailTemplate(BaseModel):
    id: UUID
    name: str                  # "follow_up", "meeting_request", "intro"
    category: str
    subject_template: str      # "Following up on {{topic}}"
    body_template: str         # Jinja2 body with {{variables}}
    required_vars: list[str]
    tone: str                  # "formal", "friendly", "concise"

class DraftRequest(BaseModel):
    mode: Literal["template", "ai"]
    template_name: str | None = None
    variables: dict | None = None        # for template mode
    brief: str | None = None             # for ai mode: "tell client deadline slipped 2 weeks"
    tone: str = "professional"
    recipient_context: str | None = None  # "first email to new client" — improves AI quality
    max_length: int | None = None

class EmailDraft(BaseModel):
    id: UUID
    subject: str
    body: str
    mode_used: str
    created_at: datetime
Core endpoints
EndpointPurposePOST /templatesCreate a reusable templateGET /templatesList/filter templates by categoryPOST /draftsGenerate a draft (template fill or AI generation)GET /drafts/{id}Fetch a saved draftPATCH /drafts/{id}Edit/regenerate a draftPOST /drafts/{id}/feedbackCapture accept/reject/edit signal for future tuning
Template engine logic

Templates stored with {{variable}} placeholders (Jinja2 syntax).
On request, validate that all required_vars are present in the payload before rendering — fail fast with a clear 422 rather than silently rendering {{topic}} literally.
Keep a small starter library: follow-up, meeting request, introduction, thank-you, apology/delay notice, proposal cover note.

AI generation logic
For the ai mode, the brief + tone + recipient_context get assembled into a structured prompt server-side (not exposed raw to the client) so output stays consistent:
pythonSYSTEM_PROMPT = """You write professional emails. Given a brief and tone,
produce ONLY a JSON object: {"subject": "...", "body": "..."}.
No preamble, no markdown fences."""
Call the Claude API with this system prompt + the user's brief, parse the JSON response, validate it, store it. Add retry-on-malformed-JSON logic (one retry with an explicit "return valid JSON only" reminder) since occasional formatting drift is normal for structured-output prompts.
Project structure
email_draft_service/
├── app/
│   ├── main.py
│   ├── api/
│   │   ├── templates.py
│   │   ├── drafts.py
│   │   └── auth.py
│   ├── core/
│   │   ├── config.py
│   │   └── security.py
│   ├── engines/
│   │   ├── template_engine.py
│   │   └── ai_engine.py
│   ├── models/          # SQLAlchemy
│   ├── schemas/         # Pydantic
│   └── db/
├── alembic/
├── tests/
├── Dockerfile
└── requirements.txt
Security & ops notes

API-key auth per client, rate-limited per key.
Never log full email bodies in plaintext if they might contain PII — log metadata (template used, mode, latency) instead.
Add a dry_run flag so callers can preview cost/latency before committing to AI mode at scale.
Cache common AI-mode briefs (hash of brief+tone) for a short TTL if the same request pattern repeats often.

Phased roadmap

Phase 1: Template CRUD + template-mode draft generation, no AI yet. Get the API contract solid.
Phase 2: Add AI mode via Claude API, JSON-mode parsing, retry logic.
Phase 3: Add draft storage, feedback endpoint, basic analytics (which templates/tones get used most).
Phase 4: Add auth, rate limiting, Dockerize, deploy.