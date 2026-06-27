import uuid
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator, model_validator
from jinja2 import Environment, TemplateSyntaxError
from jinja2.meta import find_undeclared_variables

class TemplateBase(BaseModel):
    name: str = Field(..., max_length=100, description="Unique slug name for the template")
    category: str = Field(..., max_length=100, description="Category of the template (e.g. support, sales)")
    subject_template: str = Field(..., max_length=255, description="Subject line template in Jinja2 format")
    body_template: str = Field(..., description="Email body template in Jinja2 format")
    required_vars: List[str] = Field(default_factory=list, description="List of required variables for rendering")
    tone: str = Field(default="professional", max_length=50, description="Default tone of the template")

    @field_validator("name")
    @classmethod
    def validate_name_slug(cls, v: str) -> str:
        # Check that it's a simple slug-like name
        clean = v.strip().lower().replace(" ", "_")
        if not clean:
            raise ValueError("Template name cannot be empty or just whitespace.")
        return clean

    @model_validator(mode="after")
    def validate_jinja_templates(self) -> "TemplateBase":
        env = Environment()
        # Validate subject template syntax
        try:
            subject_ast = env.parse(self.subject_template)
            subject_vars = find_undeclared_variables(subject_ast)
        except TemplateSyntaxError as e:
            raise ValueError(f"Invalid Jinja2 syntax in subject_template: {e.message}")

        # Validate body template syntax
        try:
            body_ast = env.parse(self.body_template)
            body_vars = find_undeclared_variables(body_ast)
        except TemplateSyntaxError as e:
            raise ValueError(f"Invalid Jinja2 syntax in body_template: {e.message}")

        # Collect all variables from both templates
        all_template_vars = subject_vars.union(body_vars)
        
        # Verify that all variables used in the templates are declared in required_vars (or auto-populate them if empty)
        if not self.required_vars:
            self.required_vars = sorted(list(all_template_vars))
        else:
            # Check for any variables used in template but missing in required_vars
            missing = all_template_vars - set(self.required_vars)
            if missing:
                # Instead of erroring out, we can automatically add them, or raise a validation warning.
                # Let's raise an error to keep the contract strict as requested by plan.md.
                raise ValueError(
                    f"Template uses variables that are not declared in required_vars: {', '.join(missing)}"
                )
        return self

class TemplateCreate(TemplateBase):
    pass

class TemplateUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    category: Optional[str] = Field(None, max_length=100)
    subject_template: Optional[str] = Field(None, max_length=255)
    body_template: Optional[str] = None
    required_vars: Optional[List[str]] = None
    tone: Optional[str] = Field(None, max_length=50)

    @model_validator(mode="after")
    def validate_jinja_templates(self) -> "TemplateUpdate":
        env = Environment()
        subject_vars = set()
        body_vars = set()
        
        if self.subject_template is not None:
            try:
                subject_ast = env.parse(self.subject_template)
                subject_vars = find_undeclared_variables(subject_ast)
            except TemplateSyntaxError as e:
                raise ValueError(f"Invalid Jinja2 syntax in subject_template: {e.message}")
                
        if self.body_template is not None:
            try:
                body_ast = env.parse(self.body_template)
                body_vars = find_undeclared_variables(body_ast)
            except TemplateSyntaxError as e:
                raise ValueError(f"Invalid Jinja2 syntax in body_template: {e.message}")
                
        all_template_vars = subject_vars.union(body_vars)
        
        if self.required_vars is not None:
            missing = all_template_vars - set(self.required_vars)
            if missing:
                raise ValueError(
                    f"Template uses variables that are not declared in required_vars: {', '.join(missing)}"
                )
        return self

class TemplateResponse(TemplateBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
        json_encoders = {
            uuid.UUID: str,
            datetime: lambda v: v.isoformat()
        }
