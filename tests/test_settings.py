"""
Unit & Integration tests for Settings API endpoints and user API keys management.
"""

from fastapi.testclient import TestClient
from deepcode.api import app

client = TestClient(app)

def test_get_settings():
    response = client.get("/api/settings")
    assert response.status_code == 200
    data = response.json()
    assert "settings" in data
    assert "model_provider" in data["settings"]
    assert "llm_model" in data["settings"]

def test_update_settings():
    payload = {
        "model_provider": "anthropic",
        "llm_model": "claude-3-5-sonnet-20240620",
        "openai_api_key": "sk-test-user-key",
        "anthropic_api_key": "sk-ant-test-user-key"
    }
    response = client.post("/api/settings", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SUCCESS"
    assert data["settings"]["model_provider"] == "anthropic"
    assert data["settings"]["openai_api_key_set"] is True

def test_launch_task_with_user_keys():
    response = client.post(
        "/api/agents/task",
        json={
            "user_request": "Refactor database models",
            "provider": "openai",
            "model_name": "gpt-4o",
            "openai_api_key": "sk-user-key-123"
        },
        headers={
            "X-Model-Provider": "openai",
            "X-Model-Name": "gpt-4o",
            "X-OpenAI-Api-Key": "sk-user-key-123"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "LAUNCHED"
    assert data["provider"] == "openai"
