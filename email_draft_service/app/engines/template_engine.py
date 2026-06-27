from jinja2 import Environment, TemplateError

class TemplateValidationError(Exception):
    def __init__(self, missing_vars: list[str]):
        self.missing_vars = missing_vars
        self.message = f"Missing required template variables: {', '.join(missing_vars)}"
        super().__init__(self.message)

def render_email_template(
    subject_template: str,
    body_template: str,
    variables: dict,
    required_vars: list[str]
) -> tuple[str, str]:
    """
    Renders Jinja2 subject and body templates with given variables.
    Validates that all required_vars are present in variables before rendering.
    """
    provided_keys = set(variables.keys()) if variables else set()
    missing_vars = [var for var in required_vars if var not in provided_keys]
    
    if missing_vars:
        raise TemplateValidationError(missing_vars)
        
    env = Environment()
    try:
        subj_tmpl = env.from_string(subject_template)
        body_tmpl = env.from_string(body_template)
        
        # Render
        render_context = variables or {}
        subject = subj_tmpl.render(**render_context)
        body = body_tmpl.render(**render_context)
        
        return subject.strip(), body.strip()
    except TemplateError as e:
        raise ValueError(f"Failed to render templates: {str(e)}")
