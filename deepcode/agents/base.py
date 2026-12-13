"""
Base subagent abstraction for DeepCode AI.

All LLM communication is routed through the OmniRoute ModelRouter singleton,
providing automatic provider selection, failover, retries, and telemetry for
every agent invocation.
"""

from typing import Any, Callable, Dict, List, Optional

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool

from deepcode.logging.logger import logger
from deepcode.router import ModelRouter, RouterRequest, RouteMetrics

# Optional callback registered by the API layer to broadcast metrics via WebSocket.
_metric_callback: Optional[Callable[[RouteMetrics], None]] = None


def set_metric_callback(callback: Callable[[RouteMetrics], None]) -> None:
    """Register a process-wide callback invoked after every agent LLM call."""
    global _metric_callback
    _metric_callback = callback
    # Wire into ModelRouter once so metrics are never double-counted.
    ModelRouter.get_instance().set_metric_callback(callback)


class BaseSubagent:
    """
    Specialised subagent wrapping OmniRoute ModelRouter, custom tools,
    a system prompt, and invocation node logic.

    Every call to ``run()`` is routed through the ModelRouter singleton which
    applies routing strategy, failover, and telemetry automatically, and executes
    a bounded tool-calling ReAct loop so tool outputs are fed back to the LLM.
    """

    def __init__(
        self,
        name: str,
        system_prompt: str,
        tools: List[BaseTool],
        preferred_provider: Optional[str] = None,
        preferred_model: Optional[str] = None,
        max_iterations: int = 5,
    ) -> None:
        self.name = name
        self.system_prompt = system_prompt
        self.tools = tools
        self.tool_map: Dict[str, BaseTool] = {t.name: t for t in tools}
        self.preferred_provider = preferred_provider
        self.preferred_model = preferred_model
        self.max_iterations = max_iterations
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
        applies retries and failover as needed. When the LLM emits tool calls,
        results are fed back as ToolMessages up to ``max_iterations`` turns.
        """
        logger.log_decision(self.name, f"Executing subagent task: {prompt[:80]}...")

        messages: List[BaseMessage] = [SystemMessage(content=self.system_prompt)]
        if history:
            messages.extend(history)
        messages.append(HumanMessage(content=prompt))

        tool_results: List[Dict[str, Any]] = []
        output_content = ""
        last_metrics: Optional[RouteMetrics] = None

        try:
            for iteration in range(max(1, self.max_iterations)):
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
                last_metrics = metrics
                messages.append(raw_response)

                raw_content = (
                    raw_response.content
                    if hasattr(raw_response, "content")
                    else raw_response
                )
                if isinstance(raw_content, list):
                    output_content = "\n".join(
                        str(item["text"]) if isinstance(item, dict) and "text" in item else str(item)
                        for item in raw_content
                        if not isinstance(item, dict) or "text" in item
                    )
                else:
                    output_content = str(raw_content)

                tool_calls = getattr(raw_response, "tool_calls", []) or []
                if not tool_calls:
                    break

                # Execute each requested tool call and append ToolMessage for next turn
                for call in tool_calls:
                    tname = call.get("name")
                    args = call.get("args", {})
                    call_id = call.get("id") or f"{self.name}_{iteration}_{tname}"
                    if tname in self.tool_map:
                        logger.log_tool_call(tname, args, agent=self.name)
                        try:
                            res = self.tool_map[tname].invoke(args)
                            res_text = str(res)
                        except Exception as tool_ex:
                            res_text = f"Tool error ({tname}): {tool_ex}"
                        tool_results.append({"tool": tname, "output": res_text})
                        messages.append(ToolMessage(content=res_text, tool_call_id=call_id))
                    else:
                        err_text = f"Unknown tool requested: {tname}"
                        tool_results.append({"tool": tname or "unknown", "output": err_text})
                        messages.append(ToolMessage(content=err_text, tool_call_id=call_id))

            if last_metrics is not None:
                logger.log_decision(
                    self.name,
                    f"Completed via {last_metrics.provider}/{last_metrics.model} "
                    f"({last_metrics.total_tokens} tokens, {last_metrics.latency_ms:.0f}ms, "
                    f"${last_metrics.estimated_cost_usd:.6f})",
                )

            return {
                "agent_name": self.name,
                "content": output_content,
                "tool_results": tool_results,
                "status": "SUCCESS",
                "metrics": last_metrics.as_ws_payload() if last_metrics else {},
            }

        except Exception as ex:
            logger.log_failure(self.name, str(ex))
            return {
                "agent_name": self.name,
                "content": f"Error executing subagent '{self.name}': {str(ex)}",
                "tool_results": tool_results,
                "status": "FAILED",
                "metrics": last_metrics.as_ws_payload() if last_metrics else {},
            }

