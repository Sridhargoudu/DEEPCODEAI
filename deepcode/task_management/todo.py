"""
Todo List Manager for DeepCode AI long-running task planning and progress tracking.
"""

from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field

class TodoStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"

class TodoItem(BaseModel):
    """An individual work item within a task execution plan."""
    id: str
    description: str
    status: TodoStatus = TodoStatus.PENDING
    assigned_agent: Optional[str] = None
    result_notes: Optional[str] = None

class TodoListManager:
    """Manages ordered list of planned sub-tasks for autonomous agent execution."""

    def __init__(self, items: Optional[List[TodoItem]] = None):
        self.items: List[TodoItem] = items or []

    def add_item(self, item_id: str, description: str, assigned_agent: Optional[str] = None) -> TodoItem:
        """Add a new task item to the todo list."""
        item = TodoItem(id=item_id, description=description, assigned_agent=assigned_agent)
        self.items.append(item)
        return item

    def update_status(self, item_id: str, status: TodoStatus, result_notes: Optional[str] = None) -> bool:
        """Update status and notes of a specific todo item."""
        for item in self.items:
            if item.id == item_id:
                item.status = status
                if result_notes:
                    item.result_notes = result_notes
                return True
        return False

    def get_pending_items(self) -> List[TodoItem]:
        """Return all items with PENDING status."""
        return [item for item in self.items if item.status == TodoStatus.PENDING]

    def is_complete(self) -> bool:
        """Check if all items in the plan are completed."""
        return all(item.status == TodoStatus.COMPLETED for item in self.items) if self.items else False

    def to_summary_markdown(self) -> str:
        """Render Todo list state as clean Markdown table for progress reporting."""
        if not self.items:
            return "No active todo items."
        
        lines = ["| ID | Description | Assigned Agent | Status | Notes |", "|---|---|---|---|---|"]
        for item in self.items:
            status_icon = {
                TodoStatus.PENDING: "[Pending]",
                TodoStatus.IN_PROGRESS: "[In Progress]",
                TodoStatus.COMPLETED: "[Completed]",
                TodoStatus.FAILED: "[Failed]"
            }.get(item.status, item.status.value)
            lines.append(f"| `{item.id}` | {item.description} | `{item.assigned_agent or 'Planner'}` | {status_icon} | {item.result_notes or '-'} |")
        return "\n".join(lines)
