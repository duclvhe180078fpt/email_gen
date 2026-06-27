import json
import re
import logging
from typing import Optional
import httpx
from fastapi import HTTPException

from app.core.config import settings

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You write professional emails. Given a brief and tone,
produce ONLY a JSON object: {"subject": "...", "body": "..."}.
No preamble, no markdown fences."""

def extract_json(text: str) -> dict:
    """
    Extracts the first valid JSON block from a string.
    Handles potential markdown block wraps and preamble text.
    """
    cleaned = text.strip()
    
    # Try direct parsing
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass
        
    # Search for anything between the first { and the last }
    match = re.search(r"(\{.*\})", cleaned, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass
            
    raise ValueError(f"Could not parse valid JSON from AI response: {text[:200]}...")

def generate_mock_draft(brief: str, tone: str, recipient_context: Optional[str] = None) -> dict:
    """
    Fallback mock draft generation for testing and zero-config demos.
    """
    subject = f"Update regarding: {brief[:40]}..." if len(brief) > 40 else f"Regarding: {brief}"
    subject = subject.replace("\n", " ").strip()
    
    recipient = "Client"
    if recipient_context:
        if "first email to new client" in recipient_context.lower():
            recipient = "New Client"
        elif "partner" in recipient_context.lower():
            recipient = "Partner"
            
    body = f"Hi {recipient},\n\n"
    
    if tone == "friendly":
        body += f"Hope you're doing great! I wanted to reach out regarding: {brief}.\n\n"
        body += "Let me know what you think and when you'd like to catch up!\n\nBest,\n[Your Name]"
    elif tone == "concise":
        body += f"Quick update: {brief}.\n\nThanks,\n[Your Name]"
    else:  # professional
        body += f"I am writing to contact you concerning: {brief}.\n\n"
        body += "Please review this information at your earliest convenience and let me know if you have any questions.\n\nSincerely,\n[Your Name]"
        
    return {
        "subject": subject,
        "body": body
    }

def generate_ai_draft(
    brief: str,
    tone: str = "professional",
    recipient_context: Optional[str] = None,
    max_length: Optional[int] = None
) -> dict:
    """
    Call custom API (OpenAI chat completions compatible format) to generate a draft email.
    If no key is configured, falls back to mock generation.
    """
    if not settings.AI_API_KEY:
        logger.warning("AI_API_KEY not configured. Falling back to mock generator.")
        return generate_mock_draft(brief, tone, recipient_context)

    headers = {
        "Authorization": f"Bearer {settings.AI_API_KEY}",
        "Content-Type": "application/json"
    }

    # Construct the instruction and brief
    prompt = f"{SYSTEM_PROMPT}\n\n"
    prompt += f"Brief: {brief}\n"
    prompt += f"Tone: {tone}\n"
    if recipient_context:
        prompt += f"Recipient Context: {recipient_context}\n"
    if max_length:
        prompt += f"Approximate Max Length: {max_length} words\n"

    payload = {
        "model": settings.AI_MODEL,
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ]
    }

    # Attempt generation with a single retry on JSON parse failure
    for attempt in range(2):
        try:
            # We use standard synchronous HTTP client since routes are synchronous
            with httpx.Client(timeout=120.0) as client:
                response = client.post(
                    settings.AI_API_URL,
                    headers=headers,
                    json=payload
                )
                
            if response.status_code != 200:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"AI API returned error: {response.text}"
                )
                
            res_data = response.json()
            content_text = res_data["choices"][0]["message"]["content"]
            parsed = extract_json(content_text)
            
            if "subject" in parsed and "body" in parsed:
                return parsed
                
            raise ValueError("JSON missing 'subject' or 'body' keys.")
            
        except Exception as e:
            logger.error(f"Error on generation attempt {attempt + 1}: {str(e)}")
            if attempt == 0:
                payload["messages"].append({
                    "role": "user",
                    "content": "REMINDER: You must output ONLY a valid JSON object with 'subject' and 'body' keys."
                })
            else:
                # If both attempts fail, raise a 500
                raise HTTPException(
                    status_code=500,
                    detail=f"Failed to generate valid email draft structure: {str(e)}"
                )
