"""
Human-in-the-Loop (HITL) approval manager for DeepCode AI.
Enforces mandatory developer authorization prior to executing destructive or high-impact actions.
Supports both interactive CLI callbacks and non-blocking async WebSocket/API approval flows.
"""

import threading
import uuid
from typing import Any, Callable, Dict, List, Optional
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
    "production_deploy",
}


class _PendingApproval:
    """Internal synchronization record for an in-flight HITL request."""

    def __init__(self, approval_id: str, task_id: str, action_name: str, action_details: str):
        self.approval_id = approval_id
        self.task_id = task_id
        self.action_name = action_name
        self.action_details = action_details
        self.event = threading.Event()
        self.decision: str = "REJECTED"
        self.feedback: Optional[str] = None

    def to_payload(self) -> Dict[str, Any]:
        return {
            "approval_id": self.approval_id,
            "task_id": self.task_id,
            "action_type": self.action_name,
            "description": self.action_details,
        }


class ApprovalManager:
    """Interceptor for sensitive operations requiring human explicit consent."""

    def __init__(
        self,
        db_manager: Optional[DatabaseManager] = None,
        approval_callback: Optional[Callable[[str, str], bool]] = None,
        on_approval_requested: Optional[Callable[[Dict[str, Any]], None]] = None,
    ):
        self.db_manager = db_manager or DatabaseManager()
        self.approval_callback = approval_callback
        self.on_approval_requested = on_approval_requested
        self._pending: Dict[str, _PendingApproval] = {}
        self._lock = threading.Lock()

    def check_approval_required(self, action_name: str) -> bool:
        """Check if an action is in the sensitive list requiring authorization."""
        return action_name in SENSITIVE_ACTIONS

    def list_pending_approvals(self) -> List[Dict[str, Any]]:
        """Return all currently awaiting HITL approval payloads."""
        with self._lock:
            return [item.to_payload() for item in self._pending.values()]

    def respond_to_approval(
        self,
        approval_id: str,
        decision: str,
        feedback: Optional[str] = None,
    ) -> bool:
        """
        Resolve a pending approval request submitted via REST API / WebSocket.
        Returns True if the pending approval existed and was resolved.
        """
        normalized = decision.strip().upper()
        if normalized not in ("APPROVED", "REJECTED"):
            normalized = "REJECTED"

        with self._lock:
            pending = self._pending.get(approval_id)
            if not pending:
                logger.log_decision(
                    "ApprovalManager",
                    f"Approval '{approval_id}' not found or already resolved (recording decision={normalized}).",
                )
                return False
            pending.decision = normalized
            pending.feedback = feedback
            pending.event.set()
            return True

    def request_approval_async(
        self,
        task_id: str,
        action_name: str,
        action_details: str,
        timeout: float = 300.0,
    ) -> bool:
        """
        Non-CLI approval flow: emits an approval request payload and blocks the worker
        thread until respond_to_approval() is called or timeout expires.
        """
        approval_id = f"appr_{uuid.uuid4().hex[:8]}"
        pending = _PendingApproval(approval_id, task_id, action_name, action_details)

        with self._lock:
            self._pending[approval_id] = pending

        logger.log_approval_request(action_name, action_details, auto_approved=False)

        if self.on_approval_requested:
            try:
                self.on_approval_requested(pending.to_payload())
            except Exception as ex:
                logger.log_failure("ApprovalManager", f"Failed to broadcast approval request: {ex}")

        signaled = pending.event.wait(timeout=timeout)
        with self._lock:
            self._pending.pop(approval_id, None)

        approved = signaled and pending.decision == "APPROVED"
        audit_record = ApprovalAuditRecord(
            audit_id=f"audit_{uuid.uuid4().hex[:8]}",
            task_id=task_id,
            action_name=action_name,
            action_details=action_details,
            decision="APPROVED" if approved else "REJECTED",
            reason=pending.feedback or ("API/IDE User decision" if signaled else "Approval timeout"),
        )
        try:
            self.db_manager.log_approval_audit(audit_record)
        except Exception:
            pass
        return approved

    def request_approval(
        self,
        task_id: str,
        action_name: str,
        action_details: str,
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
        elif self.on_approval_requested:
            return self.request_approval_async(task_id, action_name, action_details)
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
            reason=reason,
        )
        self.db_manager.log_approval_audit(audit_record)

        return decision
