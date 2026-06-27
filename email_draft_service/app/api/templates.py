import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.models import EmailTemplate
from app.schemas.template import TemplateCreate, TemplateUpdate, TemplateResponse

router = APIRouter()

@router.post("/", response_model=TemplateResponse, status_code=status.HTTP_201_CREATED)
def create_template(
    template_in: TemplateCreate,
    db: Session = Depends(get_db)
):
    """
    Create a new email template.
    """
    # Check uniqueness of name
    query = select(EmailTemplate).where(EmailTemplate.name == template_in.name)
    result = db.execute(query)
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Template with name '{template_in.name}' already exists."
        )

    db_template = EmailTemplate(
        name=template_in.name,
        category=template_in.category,
        subject_template=template_in.subject_template,
        body_template=template_in.body_template,
        required_vars=template_in.required_vars,
        tone=template_in.tone
    )
    db.add(db_template)
    db.commit()
    db.refresh(db_template)
    return db_template

@router.get("/", response_model=List[TemplateResponse])
def list_templates(
    category: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    List all email templates, optionally filtered by category.
    """
    query = select(EmailTemplate)
    if category:
        query = query.where(EmailTemplate.category == category)
    
    result = db.execute(query)
    return result.scalars().all()

@router.get("/{template_id}", response_model=TemplateResponse)
def get_template(
    template_id: uuid.UUID,
    db: Session = Depends(get_db)
):
    """
    Get a template by ID.
    """
    db_template = db.get(EmailTemplate, template_id)
    if not db_template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found"
        )
    return db_template

@router.put("/{template_id}", response_model=TemplateResponse)
def update_template(
    template_id: uuid.UUID,
    template_in: TemplateUpdate,
    db: Session = Depends(get_db)
):
    """
    Update an existing template.
    """
    db_template = db.get(EmailTemplate, template_id)
    if not db_template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found"
        )
    
    update_data = template_in.model_dump(exclude_unset=True)
    
    # If name is updated, check for conflict
    if "name" in update_data and update_data["name"] != db_template.name:
        query = select(EmailTemplate).where(EmailTemplate.name == update_data["name"])
        result = db.execute(query)
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Template with name '{update_data['name']}' already exists."
            )
            
    for key, value in update_data.items():
        setattr(db_template, key, value)
        
    db.add(db_template)
    db.commit()
    db.refresh(db_template)
    return db_template

@router.delete("/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_template(
    template_id: uuid.UUID,
    db: Session = Depends(get_db)
):
    """
    Delete a template.
    """
    db_template = db.get(EmailTemplate, template_id)
    if not db_template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found"
        )
    db.delete(db_template)
    db.commit()
    return None
