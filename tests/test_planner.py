"""
Tests for PlannerOrchestrator and parallel subagent execution.
"""

from deepcode.graph.planner import PlannerOrchestrator
from deepcode.graph.parallel import execute_subagents_parallel
from deepcode.agents.repo_analyzer import create_repo_analyzer
from deepcode.agents.security_agent import create_security_agent

def test_planner_plan_task(temp_dir):
    planner = PlannerOrchestrator()
    task_id, todo_mgr = planner.plan_task("Fix bug in user authentication token generation")
    assert task_id.startswith("task_")
    assert len(todo_mgr.items) >= 4
    assert todo_mgr.items[0].assigned_agent == "RepoAnalyzer"

def test_parallel_subagent_execution():
    agents = [
        (create_repo_analyzer(), "Scan repository"),
        (create_security_agent(), "Scan secrets")
    ]
    results = execute_subagents_parallel(agents)
    assert "RepoAnalyzer" in results
    assert "SecurityAgent" in results
    assert results["RepoAnalyzer"]["agent_name"] == "RepoAnalyzer"
