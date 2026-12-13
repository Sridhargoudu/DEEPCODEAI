"""
Provider catalog and cost tables for OmniRoute ModelRouter.

Defines all supported LLM providers, their models, pricing, quality scores,
and estimated latencies for intelligent routing decisions.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass(frozen=True)
class ModelSpec:
    """Specification for a single LLM model including pricing and capability metadata."""

    name: str
    provider: str
    cost_per_1m_input: float   # USD per 1,000,000 input tokens
    cost_per_1m_output: float  # USD per 1,000,000 output tokens
    quality_score: float       # 0–10 subjective quality rating
    avg_latency_ms: float      # Estimated first-token latency in milliseconds
    context_window: int        # Maximum context size in tokens
    supports_tools: bool       # Tool / function calling support
    supports_vision: bool      # Image input support
    supports_streaming: bool   # Streaming output support


# ---------------------------------------------------------------------------
# Canonical model catalog
# ---------------------------------------------------------------------------

MODEL_CATALOG: Dict[str, ModelSpec] = {
    # ── OpenAI ───────────────────────────────────────────────────────────────
    "gpt-4o": ModelSpec(
        name="gpt-4o", provider="openai",
        cost_per_1m_input=2.50, cost_per_1m_output=10.00,
        quality_score=9.5, avg_latency_ms=1200,
        context_window=128_000, supports_tools=True, supports_vision=True, supports_streaming=True,
    ),
    "gpt-4o-mini": ModelSpec(
        name="gpt-4o-mini", provider="openai",
        cost_per_1m_input=0.15, cost_per_1m_output=0.60,
        quality_score=8.0, avg_latency_ms=800,
        context_window=128_000, supports_tools=True, supports_vision=True, supports_streaming=True,
    ),
    "gpt-4-turbo": ModelSpec(
        name="gpt-4-turbo", provider="openai",
        cost_per_1m_input=10.00, cost_per_1m_output=30.00,
        quality_score=9.0, avg_latency_ms=2000,
        context_window=128_000, supports_tools=True, supports_vision=True, supports_streaming=True,
    ),
    "gpt-3.5-turbo": ModelSpec(
        name="gpt-3.5-turbo", provider="openai",
        cost_per_1m_input=0.50, cost_per_1m_output=1.50,
        quality_score=7.0, avg_latency_ms=500,
        context_window=16_000, supports_tools=True, supports_vision=False, supports_streaming=True,
    ),

    # ── Anthropic ────────────────────────────────────────────────────────────
    "claude-3-5-sonnet-20241022": ModelSpec(
        name="claude-3-5-sonnet-20241022", provider="anthropic",
        cost_per_1m_input=3.00, cost_per_1m_output=15.00,
        quality_score=9.2, avg_latency_ms=1500,
        context_window=200_000, supports_tools=True, supports_vision=True, supports_streaming=True,
    ),
    "claude-3-opus-20240229": ModelSpec(
        name="claude-3-opus-20240229", provider="anthropic",
        cost_per_1m_input=15.00, cost_per_1m_output=75.00,
        quality_score=9.5, avg_latency_ms=3000,
        context_window=200_000, supports_tools=True, supports_vision=True, supports_streaming=True,
    ),
    "claude-3-haiku-20240307": ModelSpec(
        name="claude-3-haiku-20240307", provider="anthropic",
        cost_per_1m_input=0.25, cost_per_1m_output=1.25,
        quality_score=7.5, avg_latency_ms=600,
        context_window=200_000, supports_tools=True, supports_vision=True, supports_streaming=True,
    ),

    # ── Google Gemini ────────────────────────────────────────────────────────
    "gemini-3.8-flash": ModelSpec(
        name="gemini-3.8-flash", provider="google",
        cost_per_1m_input=0.15, cost_per_1m_output=0.60,
        quality_score=9.3, avg_latency_ms=550,
        context_window=1_000_000, supports_tools=True, supports_vision=True, supports_streaming=True,
    ),
    "gemini-2.5-pro": ModelSpec(
        name="gemini-2.5-pro", provider="google",
        cost_per_1m_input=1.25, cost_per_1m_output=10.00,
        quality_score=9.5, avg_latency_ms=1500,
        context_window=1_000_000, supports_tools=True, supports_vision=True, supports_streaming=True,
    ),
    "gemini-2.5-flash": ModelSpec(
        name="gemini-2.5-flash", provider="google",
        cost_per_1m_input=0.15, cost_per_1m_output=0.60,
        quality_score=8.7, avg_latency_ms=600,
        context_window=1_000_000, supports_tools=True, supports_vision=True, supports_streaming=True,
    ),
    "gemini-1.5-pro": ModelSpec(
        name="gemini-1.5-pro", provider="google",
        cost_per_1m_input=1.25, cost_per_1m_output=5.00,
        quality_score=8.5, avg_latency_ms=1800,
        context_window=1_000_000, supports_tools=True, supports_vision=True, supports_streaming=True,
    ),
    "gemini-1.5-flash": ModelSpec(
        name="gemini-1.5-flash", provider="google",
        cost_per_1m_input=0.075, cost_per_1m_output=0.30,
        quality_score=7.8, avg_latency_ms=700,
        context_window=1_000_000, supports_tools=True, supports_vision=True, supports_streaming=True,
    ),
    "gemini-2.0-flash": ModelSpec(
        name="gemini-2.0-flash", provider="google",
        cost_per_1m_input=0.10, cost_per_1m_output=0.40,
        quality_score=8.2, avg_latency_ms=650,
        context_window=1_000_000, supports_tools=True, supports_vision=True, supports_streaming=True,
    ),

    # ── DeepSeek ─────────────────────────────────────────────────────────────
    "deepseek-chat": ModelSpec(
        name="deepseek-chat", provider="deepseek",
        cost_per_1m_input=0.14, cost_per_1m_output=0.28,
        quality_score=8.0, avg_latency_ms=1000,
        context_window=64_000, supports_tools=True, supports_vision=False, supports_streaming=True,
    ),
    "deepseek-coder": ModelSpec(
        name="deepseek-coder", provider="deepseek",
        cost_per_1m_input=0.14, cost_per_1m_output=0.28,
        quality_score=8.5, avg_latency_ms=1000,
        context_window=64_000, supports_tools=True, supports_vision=False, supports_streaming=True,
    ),
    "deepseek-reasoner": ModelSpec(
        name="deepseek-reasoner", provider="deepseek",
        cost_per_1m_input=0.55, cost_per_1m_output=2.19,
        quality_score=9.0, avg_latency_ms=3000,
        context_window=64_000, supports_tools=False, supports_vision=False, supports_streaming=True,
    ),

    # ── Groq ─────────────────────────────────────────────────────────────────
    "llama-3.1-70b-versatile": ModelSpec(
        name="llama-3.1-70b-versatile", provider="groq",
        cost_per_1m_input=0.59, cost_per_1m_output=0.79,
        quality_score=8.2, avg_latency_ms=300,
        context_window=32_768, supports_tools=True, supports_vision=False, supports_streaming=True,
    ),
    "mixtral-8x7b-32768": ModelSpec(
        name="mixtral-8x7b-32768", provider="groq",
        cost_per_1m_input=0.24, cost_per_1m_output=0.24,
        quality_score=7.8, avg_latency_ms=350,
        context_window=32_768, supports_tools=False, supports_vision=False, supports_streaming=True,
    ),
    "gemma2-9b-it": ModelSpec(
        name="gemma2-9b-it", provider="groq",
        cost_per_1m_input=0.20, cost_per_1m_output=0.20,
        quality_score=7.0, avg_latency_ms=280,
        context_window=8_192, supports_tools=False, supports_vision=False, supports_streaming=True,
    ),
    "llama-3.3-70b-versatile": ModelSpec(
        name="llama-3.3-70b-versatile", provider="groq",
        cost_per_1m_input=0.59, cost_per_1m_output=0.79,
        quality_score=8.4, avg_latency_ms=290,
        context_window=128_000, supports_tools=True, supports_vision=False, supports_streaming=True,
    ),

    # ── Ollama (local, zero cost) ────────────────────────────────────────────
    "llama3": ModelSpec(
        name="llama3", provider="ollama",
        cost_per_1m_input=0.0, cost_per_1m_output=0.0,
        quality_score=7.5, avg_latency_ms=2000,
        context_window=8_192, supports_tools=True, supports_vision=False, supports_streaming=True,
    ),
    "mistral": ModelSpec(
        name="mistral", provider="ollama",
        cost_per_1m_input=0.0, cost_per_1m_output=0.0,
        quality_score=7.0, avg_latency_ms=1800,
        context_window=32_768, supports_tools=True, supports_vision=False, supports_streaming=True,
    ),
    "codellama": ModelSpec(
        name="codellama", provider="ollama",
        cost_per_1m_input=0.0, cost_per_1m_output=0.0,
        quality_score=7.5, avg_latency_ms=2000,
        context_window=100_000, supports_tools=True, supports_vision=False, supports_streaming=True,
    ),
    "phi3": ModelSpec(
        name="phi3", provider="ollama",
        cost_per_1m_input=0.0, cost_per_1m_output=0.0,
        quality_score=6.5, avg_latency_ms=1500,
        context_window=128_000, supports_tools=True, supports_vision=False, supports_streaming=True,
    ),
    "deepseek-coder-v2": ModelSpec(
        name="deepseek-coder-v2", provider="ollama",
        cost_per_1m_input=0.0, cost_per_1m_output=0.0,
        quality_score=8.0, avg_latency_ms=2500,
        context_window=128_000, supports_tools=True, supports_vision=False, supports_streaming=True,
    ),
}

# ---------------------------------------------------------------------------
# Provider metadata
# ---------------------------------------------------------------------------

# Default model chosen when no explicit model is specified per provider
DEFAULT_MODELS: Dict[str, str] = {
    "google":     "gemini-3.8-flash",
    "openai":     "gpt-4o",
    "anthropic":  "claude-3-5-sonnet-20241022",
    "deepseek":   "deepseek-chat",
    "groq":       "llama-3.1-70b-versatile",
    "ollama":     "llama3",
}

# Ordered failover chain – providers tried left-to-right on errors
FAILOVER_CHAIN: List[str] = ["google", "openai", "anthropic", "groq", "deepseek", "ollama"]

# Human-readable provider labels for the UI
PROVIDER_LABELS: Dict[str, str] = {
    "openai":    "OpenAI",
    "anthropic": "Anthropic Claude",
    "google":    "Google Gemini",
    "deepseek":  "DeepSeek",
    "groq":      "Groq (Ultra-Fast)",
    "ollama":    "Ollama (Local)",
}

# Models grouped by provider for UI dropdowns
PROVIDER_MODELS: Dict[str, List[str]] = {
    "openai":    ["gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "gpt-3.5-turbo"],
    "anthropic": ["claude-3-5-sonnet-20241022", "claude-3-opus-20240229", "claude-3-haiku-20240307"],
    "google":    ["gemini-3.8-flash", "gemini-2.5-pro", "gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-pro"],
    "deepseek":  ["deepseek-chat", "deepseek-coder", "deepseek-reasoner"],
    "groq":      ["llama-3.3-70b-versatile", "llama-3.1-70b-versatile", "mixtral-8x7b-32768", "gemma2-9b-it"],
    "ollama":    ["llama3", "mistral", "codellama", "phi3", "deepseek-coder-v2"],
}


def estimate_cost(model_name: str, prompt_tokens: int, completion_tokens: int) -> float:
    """Calculate estimated USD cost for a request given a model and token counts."""
    spec = MODEL_CATALOG.get(model_name)
    if spec is None:
        return 0.0
    input_cost = (prompt_tokens / 1_000_000) * spec.cost_per_1m_input
    output_cost = (completion_tokens / 1_000_000) * spec.cost_per_1m_output
    return round(input_cost + output_cost, 8)


def get_models_for_provider(provider: str) -> List[str]:
    """Return the list of available model names for a given provider."""
    return PROVIDER_MODELS.get(provider, [])


def get_spec(model_name: str) -> Optional[ModelSpec]:
    """Return the ModelSpec for a given model name, or None if unknown."""
    return MODEL_CATALOG.get(model_name)
