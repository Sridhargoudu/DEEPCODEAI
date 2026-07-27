"""
Unit tests for configuration management and LLM provider factory.
"""

import pytest
from deepcode.config import get_settings, get_llm, Settings

def test_settings_default():
    settings = get_settings()
    assert settings.model_provider in ("openai", "anthropic", "ollama")
    assert settings.llm_model is not None

def test_get_llm_openai():
    llm = get_llm(provider="openai", model_name="gpt-4o")
    assert llm is not None

def test_get_llm_anthropic():
    llm = get_llm(provider="anthropic", model_name="claude-3-5-sonnet")
    assert llm is not None

def test_get_llm_ollama():
    llm = get_llm(provider="ollama", model_name="llama3")
    assert llm is not None

def test_get_llm_invalid_provider():
    with pytest.raises(ValueError):
        get_llm(provider="invalid_provider")
