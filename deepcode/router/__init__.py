"""
OmniRoute - Universal AI Routing Layer for DeepCode Studio.
All LLM communication flows through the ModelRouter abstraction.
"""

from deepcode.router.model_router import ModelRouter
from deepcode.router.schemas import (
    RouterRequest,
    RouterResponse,
    RouteMetrics,
    RouterSettings,
    RoutingStrategy,
    AggregatedMetrics,
)

__all__ = [
    "ModelRouter",
    "RouterRequest",
    "RouterResponse",
    "RouteMetrics",
    "RouterSettings",
    "RoutingStrategy",
    "AggregatedMetrics",
]
