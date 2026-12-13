"""
Configuration management and Model Factory for DeepCode AI.
Supports OpenAI, Anthropic, Google Gemini, DeepSeek, Groq, and Ollama
configurable via environment variables or the OmniRoute ModelRouter settings API.
"""

import os
from typing import Dict, Literal, Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from langchain_core.language_models.chat_models import BaseChatModel

class Settings(BaseSettings):
    """Application settings with environment variable bindings."""
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # Provider & Model Settings (Google Gemini by default)
    model_provider: Literal["openai", "anthropic", "google", "deepseek", "groq", "ollama"] = Field(
        default="google",
        alias="MODEL_PROVIDER"
    )
    llm_model: str = Field(default="gemini-3.8-flash", alias="LLM_MODEL")
    model_temperature: float = Field(default=0.0, alias="MODEL_TEMPERATURE")

    # OmniRoute universal routing key (optional, legacy)
    omniroute_api_key: Optional[str] = Field(default=None, alias="OMNIROUTE_API_KEY")

    # Routing Strategy ("fixed" uses the configured Gemini provider directly)
    routing_strategy: str = Field(default="fixed", alias="ROUTING_STRATEGY")

    # API Keys & URLs (both GOOGLE_API_KEY and GEMINI_API_KEY are supported)
    openai_api_key: Optional[str] = Field(default=None, alias="OPENAI_API_KEY")
    anthropic_api_key: Optional[str] = Field(default=None, alias="ANTHROPIC_API_KEY")
    google_api_key: Optional[str] = Field(default=None, alias="GOOGLE_API_KEY")
    gemini_api_key: Optional[str] = Field(default=None, alias="GEMINI_API_KEY")
    deepseek_api_key: Optional[str] = Field(default=None, alias="DEEPSEEK_API_KEY")
    groq_api_key: Optional[str] = Field(default=None, alias="GROQ_API_KEY")
    ollama_base_url: str = Field(default="http://localhost:11434", alias="OLLAMA_BASE_URL")

    # GitHub Settings
    github_token: Optional[str] = Field(default=None, alias="GITHUB_TOKEN")
    github_repository: Optional[str] = Field(default=None, alias="GITHUB_REPOSITORY")

    # Paths & Logging
    filesystem_path: str = Field(default=".deepcode/storage", alias="FILESYSTEM_PATH")
    sqlite_db_path: str = Field(default=".deepcode/db/deepcode.db", alias="SQLITE_DB_PATH")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    auto_approve_safe_actions: bool = Field(default=False, alias="AUTO_APPROVE_SAFE_ACTIONS")

def get_settings() -> Settings:
    """Instantiate and return settings singleton."""
    return Settings()


def get_llm(
    provider: Optional[str] = None,
    model_name: Optional[str] = None,
    temperature: Optional[float] = None,
    openai_api_key: Optional[str] = None,
    anthropic_api_key: Optional[str] = None,
    google_api_key: Optional[str] = None,
    deepseek_api_key: Optional[str] = None,
    groq_api_key: Optional[str] = None,
    ollama_base_url: Optional[str] = None,
) -> BaseChatModel:
    """
    Legacy LLM factory kept for backward compatibility.
    New code should use ModelRouter.get_instance().route() instead.
    """
    settings = get_settings()
    prov = (provider or settings.model_provider).lower()
    model = model_name or settings.llm_model
    temp = temperature if temperature is not None else settings.model_temperature

    if prov == "openai":
        from langchain_openai import ChatOpenAI
        api_key = openai_api_key or settings.openai_api_key or os.getenv("OPENAI_API_KEY") or "mock-openai-key"
        return ChatOpenAI(model=model, temperature=temp, api_key=api_key)

    elif prov == "anthropic":
        from langchain_anthropic import ChatAnthropic
        api_key = anthropic_api_key or settings.anthropic_api_key or os.getenv("ANTHROPIC_API_KEY") or "mock-anthropic-key"
        return ChatAnthropic(model_name=model, temperature=temp, api_key=api_key)

    elif prov == "google":
        from langchain_google_genai import ChatGoogleGenerativeAI
        api_key = (
            google_api_key
            or settings.google_api_key
            or settings.gemini_api_key
            or os.getenv("GOOGLE_API_KEY")
            or os.getenv("GEMINI_API_KEY")
        )
        if not api_key:
            raise ValueError(
                "Missing Google Gemini API key. Set GOOGLE_API_KEY (or GEMINI_API_KEY) in your .env file or IDE Settings."
            )
        return ChatGoogleGenerativeAI(
            model=model if "gemini" in model else "gemini-3.8-flash",
            temperature=temp,
            google_api_key=api_key,
        )

    elif prov == "deepseek":
        from langchain_openai import ChatOpenAI
        api_key = deepseek_api_key or settings.deepseek_api_key or os.getenv("DEEPSEEK_API_KEY") or "mock-deepseek-key"
        return ChatOpenAI(model=model, temperature=temp, api_key=api_key, base_url="https://api.deepseek.com/v1")

    elif prov == "groq":
        from langchain_openai import ChatOpenAI
        api_key = groq_api_key or settings.groq_api_key or os.getenv("GROQ_API_KEY") or "mock-groq-key"
        return ChatOpenAI(model=model, temperature=temp, api_key=api_key, base_url="https://api.groq.com/openai/v1")

    elif prov == "ollama":
        from langchain_ollama import ChatOllama
        base_url = ollama_base_url or settings.ollama_base_url
        return ChatOllama(model=model, temperature=temp, base_url=base_url)

    else:
        raise ValueError(
            f"Unsupported LLM provider: '{prov}'. "
            "Choose openai, anthropic, google, deepseek, groq, or ollama."
        )


def build_router_settings() -> "RouterSettings":  # type: ignore[name-defined]
    """
    Construct an OmniRoute RouterSettings object from the current env/Settings.
    Called on API startup to seed the ModelRouter singleton.
    """
    from deepcode.router.schemas import RouterSettings, RoutingStrategy
    s = get_settings()
    # OmniRoute key acts as fallback for any provider key not explicitly set
    omni = s.omniroute_api_key or None
    # Support both GOOGLE_API_KEY and GEMINI_API_KEY env variables seamlessly
    google_key = s.google_api_key or s.gemini_api_key or os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY") or omni
    strategy = RoutingStrategy(s.routing_strategy)
    return RouterSettings(
        routing_strategy=strategy,
        failover_enabled=(strategy != RoutingStrategy.FIXED),
        default_provider=s.model_provider,
        default_model=s.llm_model,
        model_temperature=s.model_temperature,
        openai_api_key=s.openai_api_key or omni,
        anthropic_api_key=s.anthropic_api_key or omni,
        google_api_key=google_key,
        deepseek_api_key=s.deepseek_api_key or omni,
        groq_api_key=s.groq_api_key or omni,
        ollama_base_url=s.ollama_base_url,
    )
