"""
Unit & Integration tests for DeepCode Studio FastAPI endpoints.
"""

from fastapi.testclient import TestClient
from deepcode.api import app

client = TestClient(app)

def test_workspace_tree():
    response = client.get("/api/workspace/tree")
    assert response.status_code == 200
    data = response.json()
    assert "tree" in data
    assert isinstance(data["tree"], list)

def test_read_file():
    response = client.get("/api/workspace/file?path=README.md")
    assert response.status_code == 200
    data = response.json()
    assert data["path"] == "README.md"
    assert "DeepCode" in data["content"]

def test_git_status():
    response = client.get("/api/workspace/git/status")
    assert response.status_code == 200

def test_mcp_servers():
    response = client.get("/api/mcp/servers")
    assert response.status_code == 200
    data = response.json()
    assert "servers" in data
    assert len(data["servers"]) > 0

def test_launch_task():
    response = client.post(
        "/api/agents/task",
        json={"user_request": "Audit security vulnerabilities"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "task_id" in data
    assert data["status"] == "LAUNCHED"
