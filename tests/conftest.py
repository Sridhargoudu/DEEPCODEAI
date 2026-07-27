"""
Pytest configuration and shared test fixtures for DeepCode AI.
"""

import os
import shutil
import tempfile
from pathlib import Path
import pytest
from deepcode.db.database import DatabaseManager
from deepcode.storage.backend import FilesystemBackend
from deepcode.config import Settings

@pytest.fixture
def temp_dir():
    """Create a clean temporary directory for isolated file testing."""
    tmp = tempfile.mkdtemp()
    yield Path(tmp)
    shutil.rmtree(tmp, ignore_errors=True)

@pytest.fixture
def mock_db(temp_dir):
    """Instantiate a temporary SQLite database for testing."""
    db_file = temp_dir / "test_deepcode.db"
    db_mgr = DatabaseManager(db_path=str(db_file))
    return db_mgr

@pytest.fixture
def mock_storage(temp_dir):
    """Instantiate FilesystemBackend in a temporary directory."""
    storage_dir = temp_dir / "storage"
    return FilesystemBackend(base_dir=str(storage_dir))

@pytest.fixture
def sample_repo(temp_dir):
    """Create a sample mock project repository layout."""
    repo = temp_dir / "sample_project"
    repo.mkdir()
    (repo / "pyproject.toml").write_text("[project]\nname = 'sample-project'\nversion = '0.1.0'\n", encoding="utf-8")
    (repo / "main.py").write_text("def hello():\n    return 'world'\n", encoding="utf-8")
    (repo / "test_main.py").write_text("from main import hello\ndef test_hello():\n    assert hello() == 'world'\n", encoding="utf-8")
    return repo
