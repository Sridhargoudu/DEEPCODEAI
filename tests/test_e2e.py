"""
End-to-end integration tests for DeepCode AI agent execution.
"""

from deepcode.graph.builder import create_deep_agent
from deepcode.human_in_the_loop.approval import ApprovalManager

def test_full_deep_agent_e2e_workflow(sample_repo):
    def auto_approve_callback(action_name, details):
        return True

    approval_mgr = ApprovalManager(approval_callback=auto_approve_callback)
    agent = create_deep_agent(approval_manager=approval_mgr)

    user_prompt = f"Analyze sample project at '{sample_repo}' and generate documentation."
    response = agent.invoke({"user_request": user_prompt})

    assert response is not None
    assert response.get("status") == "COMPLETED"
    assert "task_id" in response
    assert len(response.get("todo_list", [])) > 0
    assert "final_summary" in response
