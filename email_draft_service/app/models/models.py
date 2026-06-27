import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Text, JSON, DateTime, ForeignKey, Uuid
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
    pass

class EmailTemplate(Base):
    __tablename__ = "email_templates"
    
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    subject_template: Mapped[str] = mapped_column(String(255), nullable=False)
    body_template: Mapped[str] = mapped_column(Text, nullable=False)
    required_vars: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    tone: Mapped[str] = mapped_column(String(50), nullable=False, default="professional")
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

class EmailDraft(Base):
    __tablename__ = "email_drafts"
    
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    mode_used: Mapped[str] = mapped_column(String(20), nullable=False)  # "template" or "ai"
    template_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("email_templates.id", ondelete="SET NULL"), nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)
    
    template = relationship("EmailTemplate")

class EmailFeedback(Base):
    __tablename__ = "email_feedbacks"
    
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    draft_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("email_drafts.id", ondelete="CASCADE"), nullable=False)
    feedback_status: Mapped[str] = mapped_column(String(20), nullable=False)  # "accepted", "rejected", "edited"
    edited_subject: Mapped[str | None] = mapped_column(String(255), nullable=True)
    edited_body: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    
    draft = relationship("EmailDraft")

