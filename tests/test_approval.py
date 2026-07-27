"""
Unit tests for Human-in-the-Loop (HITL) approval gate and audit logging.
"""

from deepcode.human_in_the_loop.approval import ApprovalManager, SENSITIVE_ACTIONS

def test_sensitive_action_detection():
    mgr = ApprovalManager()
    assert mgr.check_approval_required("git_commit") is True
    assert mgr.check_approval_required("delete_file") is True
    assert mgr.check_approval_required("read_file") is False

def test_approval_callback_approved(mock_db):
    def mock_callback(action_name, details):
        return True

    mgr = ApprovalManager(db_manager=mock_db, approval_callback=mock_callback)
    approved = mgr.request_approval("t100", "git_commit", "Commit fix to main branch")
    assert approved is True

def test_approval_callback_rejected(mock_db):
    def mock_callback(action_name, details):
        return False

    mgr = ApprovalManager(db_manager=mock_db, approval_callback=mock_callback)
    approved = mgr.request_approval("t100", "delete_file", "Delete production database configuration")
    assert approved is False
