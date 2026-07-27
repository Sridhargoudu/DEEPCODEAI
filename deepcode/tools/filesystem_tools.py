"""
Filesystem storage tools for persisting patches, reports, reviews, and logs.
"""

from typing import Dict, Any
from langchain_core.tools import tool
from deepcode.storage.backend import FilesystemBackend
from deepcode.logging.logger import logger

_backend = FilesystemBackend()

@tool
def save_patch(task_id: str, patch_content: str, patch_name: str = "changes") -> str:
    """Save code git diff or patch artifact to persistent storage."""
    logger.log_tool_call("save_patch", {"task_id": task_id, "patch_name": patch_name})
    path = _backend.save_patch(task_id, patch_content, patch_name)
    return f"Saved patch artifact to '{path}'."

@tool
def save_report(report_name: str, report_summary: str) -> str:
    """Save structured audit or analysis report to disk."""
    logger.log_tool_call("save_report", {"report_name": report_name})
    path = _backend.save_report(report_name, {"summary": report_summary})
    return f"Saved report artifact to '{path}'."

@tool
def save_review(task_id: str, review_markdown: str) -> str:
    """Save code review markdown report to persistent storage."""
    logger.log_tool_call("save_review", {"task_id": task_id})
    path = _backend.save_review(task_id, review_markdown)
    return f"Saved code review artifact to '{path}'."

@tool
def save_logs(log_name: str, content: str) -> str:
    """Save raw execution stdout/stderr log to persistent storage."""
    logger.log_tool_call("save_logs", {"log_name": log_name})
    path = _backend.save_log(log_name, content)
    return f"Saved execution log to '{path}'."
