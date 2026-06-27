import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.models import EmailTemplate, EmailDraft, EmailFeedback
from app.schemas.draft import DraftRequest, DraftResponse, FeedbackCreate, FeedbackResponse
from app.engines.template_engine import render_email_template, TemplateValidationError
from app.engines.ai_engine import generate_ai_draft

router = APIRouter()

@router.post("/", response_model=DraftResponse, status_code=status.HTTP_201_CREATED)
def generate_draft(
    request: DraftRequest,
    db: Session = Depends(get_db)
):
    """
    Generate an email draft.
    - Mode 'template': fills a pre-defined template with variables.
    - Mode 'ai': writes a custom email draft from a brief using the Claude API.
    """
    subject = ""
    body = ""
    template_id = None

    if request.mode == "template":
        if not request.template_name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="template_name is required when mode is 'template'"
            )
        
        # Fetch template
        query = select(EmailTemplate).where(EmailTemplate.name == request.template_name)
        result = db.execute(query)
        template = result.scalar_one_or_none()
        
        if not template:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Template with name '{request.template_name}' not found."
            )
            
        template_id = template.id
        variables = request.variables or {}
        
        try:
            subject, body = render_email_template(
                subject_template=template.subject_template,
                body_template=template.body_template,
                variables=variables,
                required_vars=template.required_vars
            )
        except TemplateValidationError as e:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=e.message
            )
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )

    elif request.mode == "ai":
        if not request.brief:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="brief is required when mode is 'ai'"
            )
            
        try:
            ai_result = generate_ai_draft(
                brief=request.brief,
                tone=request.tone,
                recipient_context=request.recipient_context,
                max_length=request.max_length
            )
            subject = ai_result.get("subject", "")
            body = ai_result.get("body", "")
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"AI generation failed: {str(e)}"
            )

    # Prepare database record
    db_draft = EmailDraft(
        id=uuid.uuid4(),
        subject=subject,
        body=body,
        mode_used=request.mode,
        template_id=template_id
    )

    if not request.dry_run:
        db.add(db_draft)
        db.commit()
        db.refresh(db_draft)
    else:
        # Mock values for response (not saved to DB)
        import datetime
        db_draft.created_at = datetime.datetime.now(datetime.timezone.utc)
        db_draft.updated_at = datetime.datetime.now(datetime.timezone.utc)

    return db_draft

@router.get("/", response_model=List[DraftResponse])
def list_drafts(
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """
    List saved drafts.
    """
    query = select(EmailDraft).order_by(EmailDraft.created_at.desc()).offset(offset).limit(limit)
    result = db.execute(query)
    return result.scalars().all()

@router.get("/{draft_id}", response_model=DraftResponse)
def get_draft(
    draft_id: uuid.UUID,
    db: Session = Depends(get_db)
):
    """
    Retrieve a saved draft by ID.
    """
    db_draft = db.get(EmailDraft, draft_id)
    if not db_draft:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Draft not found"
        )
    return db_draft

@router.patch("/{draft_id}", response_model=DraftResponse)
def edit_draft(
    draft_id: uuid.UUID,
    subject: Optional[str] = None,
    body: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Manually edit or override the subject and/or body of a saved draft.
    """
    db_draft = db.get(EmailDraft, draft_id)
    if not db_draft:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Draft not found"
        )
        
    if subject is not None:
        db_draft.subject = subject
    if body is not None:
        db_draft.body = body
        
    db.add(db_draft)
    db.commit()
    db.refresh(db_draft)
    return db_draft

@router.post("/{draft_id}/feedback", response_model=FeedbackResponse, status_code=status.HTTP_201_CREATED)
def submit_feedback(
    draft_id: uuid.UUID,
    feedback_in: FeedbackCreate,
    db: Session = Depends(get_db)
):
    """
    Submit user acceptance or edit feedback for a generated draft.
    """
    db_draft = db.get(EmailDraft, draft_id)
    if not db_draft:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Draft not found"
        )
        
    db_feedback = EmailFeedback(
        draft_id=draft_id,
        feedback_status=feedback_in.feedback_status,
        edited_subject=feedback_in.edited_subject,
        edited_body=feedback_in.edited_body
    )
    db.add(db_feedback)
    db.commit()
    db.refresh(db_feedback)
    return db_feedback
