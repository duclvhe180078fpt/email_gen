from app.core.config import settings

def test_create_template(client):
    response = client.post(
        f"{settings.API_V1_STR}/templates/",
        json={
            "name": "follow_up_test",
            "category": "sales",
            "subject_template": "Follow up regarding {{topic}}",
            "body_template": "Hi {{name}},\n\nJust checking in about {{topic}}.",
            "required_vars": ["name", "topic"],
            "tone": "friendly"
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "follow_up_test"
    assert data["required_vars"] == ["name", "topic"]
    assert "id" in data

def test_create_template_invalid_jinja(client):
    response = client.post(
        f"{settings.API_V1_STR}/templates/",
        json={
            "name": "invalid_jinja",
            "category": "sales",
            "subject_template": "Follow up regarding {{topic",  # Missing }}
            "body_template": "Hi {{name}}",
            "required_vars": ["name", "topic"]
        }
    )
    assert response.status_code == 422
    # Verify validation message contains info about Jinja2 syntax error
    error_msg = response.json()["detail"][0]["msg"]
    assert "Invalid Jinja2 syntax" in error_msg

def test_create_template_missing_vars_in_required_vars(client):
    response = client.post(
        f"{settings.API_V1_STR}/templates/",
        json={
            "name": "missing_required_var",
            "category": "sales",
            "subject_template": "Follow up regarding {{topic}}",
            "body_template": "Hi {{name}}",
            "required_vars": ["name"]  # Missing 'topic' which is in template
        }
    )
    assert response.status_code == 422
    error_msg = response.json()["detail"][0]["msg"]
    assert "Template uses variables that are not declared in required_vars" in error_msg

def test_list_templates(client):
    response = client.get(f"{settings.API_V1_STR}/templates/")
    assert response.status_code == 200
    data = response.json()
    # The starter library templates should be seeded and listed
    names = [t["name"] for t in data]
    assert "follow_up" in names
    assert "meeting_request" in names

def test_get_template(client):
    list_response = client.get(f"{settings.API_V1_STR}/templates/")
    first_template = list_response.json()[0]
    
    response = client.get(f"{settings.API_V1_STR}/templates/{first_template['id']}")
    assert response.status_code == 200
    assert response.json()["id"] == first_template["id"]

def test_update_template(client):
    list_response = client.get(f"{settings.API_V1_STR}/templates/")
    template = list_response.json()[0]
    
    response = client.put(
        f"{settings.API_V1_STR}/templates/{template['id']}",
        json={
            "category": "new_category_updated",
            "tone": "formal"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["category"] == "new_category_updated"
    assert data["tone"] == "formal"
