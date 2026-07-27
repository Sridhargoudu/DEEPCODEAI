"""
Data models and SQLite schema definitions for DeepCode AI metadata persistence.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

class TaskRecord(BaseModel):
    """Represents an overall autonomous task executed by DeepCode AI."""
    task_id: str
    description: str
    status: str = Field(default="PENDING")  # PENDING, IN_PROGRESS, COMPLETED, FAILED, WAITING_APPROVAL
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    result_summary: Optional[str] = None

class StepRecord(BaseModel):
    """Represents an individual step or tool call executed by a subagent."""
    step_id: str
    task_id: str
    agent_name: str
    action_type: str  # TOOL_CALL, DELEGATION, THINKING, APPROVAL_REQUEST
    details: str
    status: str = Field(default="SUCCESS")
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())

class ApprovalAuditRecord(BaseModel):
    """Audit log record for human-in-the-loop approval decisions."""
    audit_id: str
    task_id: str
    action_name: str
    action_details: str
    decision: str  # APPROVED, REJECTED
    reason: Optional[str] = None
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
