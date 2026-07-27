"""
Unit & Integration tests for local machine project loading, directory listing, & deep path resolution.
"""

import os
from fastapi.testclient import TestClient
from deepcode.api import app, _resolve_project_directory

client = TestClient(app)

def test_resolve_project_directory():
    cwd = os.getcwd()
    resolved = _resolve_project_directory(cwd)
    assert resolved == os.path.abspath(cwd)

    folder_basename = os.path.basename(cwd)
    resolved_rel = _resolve_project_directory(folder_basename)
    assert resolved_rel is not None
    assert os.path.exists(resolved_rel)

def test_list_local_directories():
    response = client.get("/api/workspace/dirs")
    assert response.status_code == 200
    data = response.json()
    assert "current_path" in data
    assert "directories" in data
    assert isinstance(data["directories"], list)

def test_open_local_project_smart():
    cwd = os.getcwd()
    folder_basename = os.path.basename(cwd)
    response = client.post("/api/workspace/open", json={"path": folder_basename})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SUCCESS"
    assert "tree" in data

def test_get_recent_local_projects():
    response = client.get("/api/workspace/recent")
    assert response.status_code == 200
    data = response.json()
    assert "projects" in data
    assert isinstance(data["projects"], list)
