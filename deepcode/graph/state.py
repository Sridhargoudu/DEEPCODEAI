"""
LangGraph state schemas for DeepCode AI agent workflows.
"""

from typing import List, Dict, Any, Optional, Annotated
import operator
from pydantic import BaseModel, Field
from langchain_core.messages import BaseMessage

class DeepAgentState(BaseModel):
    """Global state container passed through LangGraph workflow nodes."""
    task_id: str
    user_request: str
    messages: List[BaseMessage] = Field(default_factory=list)
    todo_list: List[Dict[str, Any]] = Field(default_factory=list)
    subagent_outputs: Dict[str, Any] = Field(default_factory=dict)
    current_agent: Optional[str] = None
    approval_required: bool = False
    pending_action: Optional[Dict[str, Any]] = None
    is_complete: bool = False
    final_summary: Optional[str] = None

    # OmniRoute telemetry aggregated across the whole workflow run
    router_metrics: Dict[str, Any] = Field(
        default_factory=lambda: {
            "total_prompt_tokens": 0,
            "total_completion_tokens": 0,
            "total_tokens": 0,
            "total_estimated_cost_usd": 0.0,
            "avg_latency_ms": 0.0,
            "total_requests": 0,
            "providers_used": [],
        }
    )

    class Config:
        arbitrary_types_allowed = True
