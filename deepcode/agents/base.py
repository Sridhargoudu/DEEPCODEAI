"""
Base subagent abstraction for DeepCode AI.

All LLM communication is routed through the OmniRoute ModelRouter singleton,
providing automatic provider selection, failover, retries, and telemetry for
every agent invocation.
"""

from typing import Any, Callable, Dict, List, Optional

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.tools import BaseTool

from deepcode.logging.logger import logger
from deepcode.router import ModelRouter, RouterRequest, RouteMetrics

# Optional callback registered by the API layer to broadcast metrics via WebSocket.
_metric_callback: Optional[Callable[[RouteMetrics], None]] = None


def set_metric_callback(callback: Callable[[RouteMetrics], None]) -> None:
    """Register a process-wide callback invoked after every agent LLM call."""
    global _metric_callback
    _metric_callback = callback
    # Also wire into the ModelRouter so streaming calls are captured too.
    ModelRouter.get_instance().set_metric_callback(callback)


class BaseSubagent:
    """
    Specialised subagent wrapping OmniRoute ModelRouter, custom tools,
    a system prompt, and invocation node logic.

    Every call to ``run()`` is routed through the ModelRouter singleton which
    applies routing strategy, failover, and telemetry automatically.
    """

    def __init__(
        self,
        name: str,
        system_prompt: str,
        tools: List[BaseTool],
        preferred_provider: Optional[str] = None,
        preferred_model: Optional[str] = None,
    ) -> None:
        self.name = name
        self.system_prompt = system_prompt
        self.tools = tools
        self.tool_map: Dict[str, BaseTool] = {t.name: t for t in tools}
        self.preferred_provider = preferred_provider
        self.preferred_model = preferred_model
        self._router: ModelRouter = ModelRouter.get_instance()

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def run(
        self,
        prompt: str,
        history: Optional[List[BaseMessage]] = None,
    ) -> Dict[str, Any]:
        """
        Execute the subagent for a given prompt and optional message history.

        The request is forwarded to ModelRouter which selects the best provider
        based on routing strategy, agent overrides, and key availability, then
        applies retries and failover as needed.
        """
        logger.log_decision(self.name, f"Executing subagent task: {prompt[:80]}...")

        messages: List[BaseMessage] = [SystemMessage(content=self.system_prompt)]
        if history:
            messages.extend(history)
        messages.append(HumanMessage(content=prompt))

        try:
            request = RouterRequest(
                messages=messages,
                agent_name=self.name,
                preferred_provider=self.preferred_provider,
                preferred_model=self.preferred_model,
                bind_tools=bool(self.tools),
            )
            # Attach tool list so the router can bind them when building the LLM
            request._tool_list = self.tools  # type: ignore[attr-defined]

            raw_response, metrics = self._router.route_raw(request)

            output_content = (
                str(raw_response.content)
                if hasattr(raw_response, "content")
                else str(raw_response)
            )

            # Execute any tool calls the LLM produced
            tool_calls = getattr(raw_response, "tool_calls", []) or []
            tool_results: List[Dict[str, Any]] = []
            for call in tool_calls:
                tname = call.get("name")
                args = call.get("args", {})
                if tname in self.tool_map:
                    logger.log_tool_call(tname, args, agent=self.name)
                    res = self.tool_map[tname].invoke(args)
                    tool_results.append({"tool": tname, "output": str(res)})

            # Broadcast metrics if a callback is registered
            if _metric_callback:
                try:
                    _metric_callback(metrics)
                except Exception:
                    pass

            logger.log_decision(
                self.name,
                f"Completed via {metrics.provider}/{metrics.model} "
                f"({metrics.total_tokens} tokens, {metrics.latency_ms:.0f}ms, "
                f"${metrics.estimated_cost_usd:.6f})",
            )

            return {
                "agent_name": self.name,
                "content": output_content,
                "tool_results": tool_results,
                "status": "SUCCESS",
                "metrics": metrics.as_ws_payload(),
            }

        except Exception as ex:
            logger.log_failure(self.name, str(ex))
            return {
                "agent_name": self.name,
                "content": f"Error executing subagent '{self.name}': {str(ex)}",
                "tool_results": [],
                "status": "FAILED",
                "metrics": {},
            }

