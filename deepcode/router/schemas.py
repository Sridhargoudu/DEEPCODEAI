"""
Pydantic schemas for the OmniRoute ModelRouter layer.

Defines request/response models, telemetry records, aggregated metrics,
routing strategies, and the serialisable RouterSettings configuration.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from langchain_core.messages import BaseMessage
from pydantic import BaseModel, Field, ConfigDict


# ---------------------------------------------------------------------------
# Routing strategy
# ---------------------------------------------------------------------------

class RoutingStrategy(str, Enum):
    """Determines how ModelRouter selects a provider and model for each request."""

    FIXED = "fixed"
    """Always use the provider/model specified in settings or per-agent override."""

    COST_OPTIMIZED = "cost_optimized"
    """Select the cheapest provider that has a valid API key configured."""

    LATENCY_OPTIMIZED = "latency_optimized"
    """Select the provider with the lowest estimated first-token latency."""

    QUALITY_OPTIMIZED = "quality_optimized"
    """Select the provider with the highest quality score."""

    ROUND_ROBIN = "round_robin"
    """Cycle through all available providers in round-robin order."""

    FAILOVER = "failover"
    """Use the primary provider; automatically fail over to the next on errors."""


# ---------------------------------------------------------------------------
# Per-agent override
# ---------------------------------------------------------------------------

class AgentModelOverride(BaseModel):
    """Explicit provider+model selection for a specific named subagent."""

    provider: str = Field(..., description="Provider key, e.g. 'openai'")
    model: str = Field(..., description="Model name, e.g. 'gpt-4o-mini'")


# ---------------------------------------------------------------------------
# Router configuration
# ---------------------------------------------------------------------------

class RouterSettings(BaseModel):
    """Runtime-mutable configuration for the ModelRouter singleton."""

    # Routing behaviour
    routing_strategy: RoutingStrategy = RoutingStrategy.FIXED
    max_retries: int = Field(default=3, ge=1, le=10)
    retry_delay_base_seconds: float = Field(default=0.5, ge=0.0)
    failover_enabled: bool = False

    # Default provider / model (Google Gemini Pro)
    default_provider: str = "google"
    default_model: str = "gemini-3.8-flash"
    model_temperature: float = Field(default=0.0, ge=0.0, le=2.0)

    # API keys (never logged)
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    google_api_key: Optional[str] = None
    deepseek_api_key: Optional[str] = None
    groq_api_key: Optional[str] = None
    ollama_base_url: str = "http://localhost:11434"

    # Per-agent model overrides  {agent_name -> AgentModelOverride}
    agent_overrides: Dict[str, AgentModelOverride] = Field(default_factory=dict)

    model_config = ConfigDict(use_enum_values=True)


# ---------------------------------------------------------------------------
# Request / response
# ---------------------------------------------------------------------------

class RouterRequest(BaseModel):
    """Input to ModelRouter.route() or ModelRouter.astream()."""

    messages: List[Any] = Field(..., description="LangChain BaseMessage list")
    agent_name: str = Field(default="default", description="Calling agent identifier")
    preferred_provider: Optional[str] = None
    preferred_model: Optional[str] = None
    temperature: Optional[float] = None
    bind_tools: bool = False

    model_config = ConfigDict(arbitrary_types_allowed=True)


# ---------------------------------------------------------------------------
# Telemetry
# ---------------------------------------------------------------------------

class RouteMetrics(BaseModel):
    """Telemetry record captured for every routed LLM invocation."""

    request_id: str = Field(default_factory=lambda: uuid.uuid4().hex[:12])
    agent_name: str
    provider: str
    model: str
    strategy: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    estimated_cost_usd: float = 0.0
    latency_ms: float = 0.0
    attempt: int = 1
    failover_occurred: bool = False
    success: bool = True
    error: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    def as_ws_payload(self) -> Dict[str, Any]:
        """Return a JSON-serialisable dict suitable for WebSocket broadcast."""
        return {
            "request_id": self.request_id,
            "agent_name": self.agent_name,
            "provider": self.provider,
            "model": self.model,
            "strategy": self.strategy,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
            "estimated_cost_usd": self.estimated_cost_usd,
            "latency_ms": round(self.latency_ms, 2),
            "attempt": self.attempt,
            "failover_occurred": self.failover_occurred,
            "success": self.success,
            "timestamp": self.timestamp.isoformat(),
        }


class RouterResponse(BaseModel):
    """Complete result returned by ModelRouter.route()."""

    content: str
    metrics: RouteMetrics

    model_config = ConfigDict(arbitrary_types_allowed=True)


# ---------------------------------------------------------------------------
# Aggregated metrics
# ---------------------------------------------------------------------------

class AggregatedMetrics(BaseModel):
    """Rolling summary of all ModelRouter requests for dashboard display."""

    total_requests: int = 0
    total_prompt_tokens: int = 0
    total_completion_tokens: int = 0
    total_tokens: int = 0
    total_estimated_cost_usd: float = 0.0
    avg_latency_ms: float = 0.0
    total_failovers: int = 0
    success_rate: float = 1.0
    requests_by_provider: Dict[str, int] = Field(default_factory=dict)
    requests_by_agent: Dict[str, int] = Field(default_factory=dict)
    latest_metrics: List[RouteMetrics] = Field(default_factory=list)
