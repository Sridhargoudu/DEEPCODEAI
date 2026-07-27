"""
Unit tests for SQLite database operations and FilesystemBackend storage.
"""

from deepcode.db.models import TaskRecord, StepRecord, ApprovalAuditRecord

def test_sqlite_task_and_step_persistence(mock_db):
    task = TaskRecord(task_id="t101", description="Fix issue with login token")
    mock_db.create_task(task)

    fetched = mock_db.get_task("t101")
    assert fetched is not None
    assert fetched.description == "Fix issue with login token"
    assert fetched.status == "PENDING"

    mock_db.update_task_status("t101", "COMPLETED", result_summary="Fixed login token expiry")
    updated = mock_db.get_task("t101")
    assert updated.status == "COMPLETED"
    assert updated.result_summary == "Fixed login token expiry"

    step = StepRecord(
        step_id="s1",
        task_id="t101",
        agent_name="BugFixer",
        action_type="TOOL_CALL",
        details="run_pytest"
    )
    mock_db.log_step(step)

    steps = mock_db.get_task_steps("t101")
    assert len(steps) == 1
    assert steps[0].agent_name == "BugFixer"

def test_filesystem_backend_storage(mock_storage):
    plan_path = mock_storage.save_plan("t101", {"task_id": "t101", "steps": ["s1", "s2"]})
    assert "plan_t101.json" in plan_path

    loaded_plan = mock_storage.load_plan("t101")
    assert loaded_plan["task_id"] == "t101"
    assert len(loaded_plan["steps"]) == 2

    patch_path = mock_storage.save_patch("t101", "diff --git a/main.py b/main.py")
    assert "t101_changes.patch" in patch_path

    review_path = mock_storage.save_review("t101", "# Code Review Report\n- Approved")
    assert "review_t101.md" in review_path
