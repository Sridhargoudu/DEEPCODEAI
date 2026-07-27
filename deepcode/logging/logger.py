"""
Structured JSON and console logging for DeepCode AI.
Logs decisions, tool invocations, subagent delegations, approval requests, failures, and recoveries.
"""

import json
import logging
import sys
from datetime import datetime
from typing import Any, Dict, Optional
from deepcode.config import get_settings

class StructuredLogger:
    """Structured telemetry logger writing clean JSON records and human-friendly console messages."""

    def __init__(self, name: str = "deepcode"):
        settings = get_settings()
        self.logger = logging.getLogger(name)
        self.logger.setLevel(getattr(logging, settings.log_level.upper(), logging.INFO))
        self.logger.handlers.clear()

        # Console Handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_formatter = logging.Formatter(
            "[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        console_handler.setFormatter(console_formatter)
        self.logger.addHandler(console_handler)

    def _format_event(self, event_type: str, details: Dict[str, Any]) -> str:
        payload = {
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": event_type,
            **details
        }
        return json.dumps(payload)

    def log_decision(self, agent: str, decision: str, context: Optional[Dict[str, Any]] = None) -> None:
        """Log architectural or planning decision made by an agent."""
        msg = f"Decision by [{agent}]: {decision}"
        self.logger.info(self._format_event("DECISION", {"agent": agent, "decision": decision, "context": context or {}}))

    def log_tool_call(self, tool_name: str, args: Dict[str, Any], agent: str = "agent") -> None:
        """Log invocation of a tool with its arguments."""
        self.logger.info(self._format_event("TOOL_CALL", {"agent": agent, "tool": tool_name, "args": args}))

    def log_delegation(self, parent_agent: str, subagent: str, task: str) -> None:
        """Log delegation from planner to a subagent."""
        self.logger.info(self._format_event("DELEGATION", {"from": parent_agent, "to": subagent, "task": task}))

    def log_approval_request(self, action: str, details: str, auto_approved: bool = False) -> None:
        """Log human approval gate triggering or auto-pass."""
        self.logger.info(self._format_event("APPROVAL_REQUEST", {"action": action, "details": details, "auto_approved": auto_approved}))

    def log_failure(self, agent: str, error: str, traceback_str: Optional[str] = None) -> None:
        """Log error or task failure."""
        self.logger.error(self._format_event("FAILURE", {"agent": agent, "error": error, "traceback": traceback_str}))

    def log_recovery(self, agent: str, strategy: str, attempt: int) -> None:
        """Log error recovery attempt."""
        self.logger.warning(self._format_event("RECOVERY", {"agent": agent, "strategy": strategy, "attempt": attempt}))

logger = StructuredLogger()
