"""
Deep Agent factory for DeepCode AI.
Assembles Planner, Subagents, State Graph, and Human-in-the-loop interlocks via create_deep_agent().
"""

from typing import Dict, Any, Optional
try:
    from langgraph.graph import StateGraph, END
except Exception:
    StateGraph = None
    END = "__end__"
from deepcode.graph.state import DeepAgentState
from deepcode.graph.planner import PlannerOrchestrator
from deepcode.human_in_the_loop.approval import ApprovalManager
from deepcode.logging.logger import logger

class DeepAgentRunnable:
    """Runnable wrapper executing compiled LangGraph agent workflow."""

    def __init__(self, approval_manager: Optional[ApprovalManager] = None):
        self.orchestrator = PlannerOrchestrator(approval_manager=approval_manager)

    def invoke(self, input_dict: Dict[str, Any]) -> Dict[str, Any]:
        """Invoke autonomous execution on input prompt."""
        user_request = input_dict.get("user_request") or input_dict.get("messages", [{}])[-1].get("content", "Analyze repository")
        task_id = input_dict.get("task_id", f"task_{hash(user_request) & 0xffffff:06x}")
        
        logger.log_decision("create_deep_agent", f"Invoking Deep Agent Runnable for task '{task_id}'")
        res = self.orchestrator.execute_plan(task_id, user_request)
        return res

def create_deep_agent(
    approval_manager: Optional[ApprovalManager] = None,
    enable_langgraph_native: bool = True
) -> DeepAgentRunnable:
    """
    Primary factory function to construct a production-ready LangGraph Deep Agent.
    
    Returns:
        DeepAgentRunnable ready to process complex software engineering requests.
    """
    logger.log_decision("create_deep_agent", "Building production-grade Deep Agent graph instance.")
    return DeepAgentRunnable(approval_manager=approval_manager)
