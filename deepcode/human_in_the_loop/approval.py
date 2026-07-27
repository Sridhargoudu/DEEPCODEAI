"""
Human-in-the-Loop (HITL) approval manager for DeepCode AI.
Enforces mandatory developer authorization prior to executing destructive or high-impact actions.
"""

import uuid
from typing import Callable, Optional
from deepcode.config import get_settings
from deepcode.db.database import DatabaseManager
from deepcode.db.models import ApprovalAuditRecord
from deepcode.logging.logger import logger

# Actions requiring mandatory human approval
SENSITIVE_ACTIONS = {
    "delete_file",
    "git_commit",
    "git_push",
    "force_push",
    "create_pr",
    "database_migration",
    "edit_secrets",
    "modify_ci_cd",
    "production_deploy"
}

class ApprovalManager:
    """Interceptor for sensitive operations requiring human explicit consent."""

    def __init__(
        self,
        db_manager: Optional[DatabaseManager] = None,
        approval_callback: Optional[Callable[[str, str], bool]] = None
    ):
        self.db_manager = db_manager or DatabaseManager()
        self.approval_callback = approval_callback

    def check_approval_required(self, action_name: str) -> bool:
        """Check if an action is in the sensitive list requiring authorization."""
        return action_name in SENSITIVE_ACTIONS

    def request_approval(
        self,
        task_id: str,
        action_name: str,
        action_details: str
    ) -> bool:
        """
        Request approval for an action.
        Returns True if approved, False if rejected.
        """
        settings = get_settings()

        # Check if safe actions bypass (only for non-destructive actions)
        if not self.check_approval_required(action_name) and settings.auto_approve_safe_actions:
            logger.log_approval_request(action_name, action_details, auto_approved=True)
            return True

        logger.log_approval_request(action_name, action_details, auto_approved=False)

        decision = False
        reason = None

        if self.approval_callback:
            decision = self.approval_callback(action_name, action_details)
            reason = "Callback decision"
        else:
            # Interactive CLI fallback prompt
            print(f"\n[APPROVAL GATE REQUIRED] Action: '{action_name}'")
            print(f"Details: {action_details}")
            user_input = input("Approve action execution? (y/n): ").strip().lower()
            decision = user_input in ("y", "yes")
            reason = "CLI User input"

        # Record audit log in SQLite
        audit_record = ApprovalAuditRecord(
            audit_id=f"audit_{uuid.uuid4().hex[:8]}",
            task_id=task_id,
            action_name=action_name,
            action_details=action_details,
            decision="APPROVED" if decision else "REJECTED",
            reason=reason
        )
        self.db_manager.log_approval_audit(audit_record)

        return decision
