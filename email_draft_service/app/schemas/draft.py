import uuid
from datetime import datetime
from typing import Dict, Literal, Optional
from pydantic import BaseModel, Field

class DraftRequest(BaseModel):
    mode: Literal["template", "ai"] = Field(..., description="Generation mode: 'template' or 'ai'")
    template_name: Optional[str] = Field(None, description="Name of the template (required if mode is 'template')")
    variables: Optional[Dict[str, str]] = Field(None, description="Key-value pairs to fill in the template")
    brief: Optional[str] = Field(None, description="The brief/instructions for AI generation (required if mode is 'ai')")
    tone: str = Field("professional", description="The tone of the email (e.g. professional, friendly, concise)")
    recipient_context: Optional[str] = Field(None, description="Context about the recipient to guide the AI")
    max_length: Optional[int] = Field(None, description="Max word/character count (approximate)")
    dry_run: bool = Field(False, description="If True, does not save the draft in the database")

class DraftResponse(BaseModel):
    id: uuid.UUID
    subject: str
    body: str
    mode_used: Literal["template", "ai"]
    template_id: Optional[uuid.UUID] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
        json_encoders = {
            uuid.UUID: str,
            datetime: lambda v: v.isoformat()
        }

class FeedbackCreate(BaseModel):
    feedback_status: Literal["accepted", "rejected", "edited"] = Field(..., description="User feedback action")
    edited_subject: Optional[str] = Field(None, max_length=255, description="Manually edited subject, if applicable")
    edited_body: Optional[str] = Field(None, description="Manually edited body, if applicable")

class FeedbackResponse(BaseModel):
    id: uuid.UUID
    draft_id: uuid.UUID
    feedback_status: Literal["accepted", "rejected", "edited"]
    edited_subject: Optional[str] = None
    edited_body: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True
        json_encoders = {
            uuid.UUID: str,
            datetime: lambda v: v.isoformat()
        }

