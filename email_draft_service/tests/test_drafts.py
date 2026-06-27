from app.core.config import settings

def test_generate_draft_template_mode(client):
    # Generates template-mode draft using seeded 'follow_up' template
    response = client.post(
        f"{settings.API_V1_STR}/drafts/",
        json={
            "mode": "template",
            "template_name": "follow_up",
            "variables": {
                "name": "Jane Doe",
                "topic": "API Integration Plan",
                "sender": "John Smith"
            }
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert "id" in data
    assert data["mode_used"] == "template"
    assert "Following up on API Integration Plan" in data["subject"]
    assert "Hi Jane Doe" in data["body"]

def test_generate_draft_template_mode_missing_variables(client):
    # Missing 'topic' which is required by 'follow_up'
    response = client.post(
        f"{settings.API_V1_STR}/drafts/",
        json={
            "mode": "template",
            "template_name": "follow_up",
            "variables": {
                "name": "Jane Doe",
                "sender": "John Smith"
            }
        }
    )
    assert response.status_code == 422
    assert "Missing required template variables: topic" in response.json()["detail"]

def test_generate_draft_ai_mode_mock(client):
    # Since ANTHROPIC_API_KEY is not set in test environment, it runs mock fallback
    response = client.post(
        f"{settings.API_V1_STR}/drafts/",
        json={
            "mode": "ai",
            "brief": "Request meeting to talk about proposal updates",
            "tone": "friendly",
            "recipient_context": "first email to new client"
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert "id" in data
    assert data["mode_used"] == "ai"
    assert "Regarding" in data["subject"] or "Update" in data["subject"]
    assert "New Client" in data["body"]

def test_get_drafts_history(client):
    # Generate one
    client.post(
        f"{settings.API_V1_STR}/drafts/",
        json={
            "mode": "template",
            "template_name": "follow_up",
            "variables": {
                "name": "Jane Doe",
                "topic": "API Integration Plan",
                "sender": "John Smith"
            }
        }
    )
    # Get history
    response = client.get(f"{settings.API_V1_STR}/drafts/")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert data[0]["mode_used"] == "template"

def test_edit_draft(client):
    # Generate one
    gen_response = client.post(
        f"{settings.API_V1_STR}/drafts/",
        json={
            "mode": "template",
            "template_name": "follow_up",
            "variables": {
                "name": "Jane Doe",
                "topic": "API Integration Plan",
                "sender": "John Smith"
            }
        }
    )
    draft_id = gen_response.json()["id"]
    
    # Edit it
    response = client.patch(
        f"{settings.API_V1_STR}/drafts/{draft_id}?subject=New%20Subject&body=New%20Body"
    )
    assert response.status_code == 200
    data = response.json()
    assert data["subject"] == "New Subject"
    assert data["body"] == "New Body"

def test_submit_feedback(client):
    # Generate one
    gen_response = client.post(
        f"{settings.API_V1_STR}/drafts/",
        json={
            "mode": "template",
            "template_name": "follow_up",
            "variables": {
                "name": "Jane Doe",
                "topic": "API Integration Plan",
                "sender": "John Smith"
            }
        }
    )
    draft_id = gen_response.json()["id"]
    
    # Submit feedback
    response = client.post(
        f"{settings.API_V1_STR}/drafts/{draft_id}/feedback",
        json={
            "feedback_status": "accepted"
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["draft_id"] == draft_id
    assert data["feedback_status"] == "accepted"
