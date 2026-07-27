"""
Planner & Orchestrator Node for DeepCode AI.
Decomposes complex requests into Todo plans and delegates work across specialized subagents.
"""

import uuid
from typing import Dict, Any, List, Optional
from deepcode.graph.state import DeepAgentState
from deepcode.task_management.todo import TodoListManager, TodoStatus, TodoItem
from deepcode.agents.repo_analyzer import create_repo_analyzer
from deepcode.agents.github_agent import create_github_agent
from deepcode.agents.bug_fixer import create_bug_fixer
from deepcode.agents.feature_builder import create_feature_builder
from deepcode.agents.doc_writer import create_doc_writer
from deepcode.agents.test_runner import create_test_runner
from deepcode.agents.security_agent import create_security_agent
from deepcode.agents.code_reviewer import create_code_reviewer
from deepcode.graph.parallel import execute_subagents_parallel
from deepcode.human_in_the_loop.approval import ApprovalManager
from deepcode.db.database import DatabaseManager
from deepcode.db.models import TaskRecord, StepRecord
from deepcode.storage.backend import FilesystemBackend
from deepcode.logging.logger import logger

class PlannerOrchestrator:
    """Master Planner coordinating specialized subagents and task execution."""

    def __init__(self, approval_manager: Optional[ApprovalManager] = None):
        self.db = DatabaseManager()
        self.fs = FilesystemBackend()
        self.approval = approval_manager or ApprovalManager(db_manager=self.db)
        
        # Subagent Registry
        self.subagents = {
            "RepoAnalyzer": create_repo_analyzer(),
            "GitHubAgent": create_github_agent(),
            "BugFixer": create_bug_fixer(),
            "FeatureBuilder": create_feature_builder(),
            "DocWriter": create_doc_writer(),
            "TestRunner": create_test_runner(),
            "SecurityAgent": create_security_agent(),
            "CodeReviewer": create_code_reviewer()
        }

    def plan_task(self, user_request: str) -> tuple[str, TodoListManager]:
        """Create task record in DB and initialize Todo plan."""
        task_id = f"task_{uuid.uuid4().hex[:8]}"
        self.db.create_task(TaskRecord(task_id=task_id, description=user_request))
        
        todo_mgr = TodoListManager()
        req_lower = user_request.lower()

        # Build plan dynamically based on prompt requirements
        todo_mgr.add_item("1", "Scan repository and analyze architecture", assigned_agent="RepoAnalyzer")
        
        if "security" in req_lower or "audit" in req_lower or "scan" in req_lower:
            todo_mgr.add_item("2", "Run security secrets & static AST scan", assigned_agent="SecurityAgent")
        
        if "fix" in req_lower or "bug" in req_lower or "issue" in req_lower:
            todo_mgr.add_item("3", "Perform root cause analysis and apply bug fix", assigned_agent="BugFixer")
        elif "feature" in req_lower or "create" in req_lower or "build" in req_lower:
            todo_mgr.add_item("3", "Implement requested feature and tests", assigned_agent="FeatureBuilder")
            
        todo_mgr.add_item("4", "Execute test suite & linter checks", assigned_agent="TestRunner")
        todo_mgr.add_item("5", "Conduct code review on git changes", assigned_agent="CodeReviewer")
        todo_mgr.add_item("6", "Update project documentation & release notes", assigned_agent="DocWriter")

        # Save plan artifact in FilesystemBackend
        self.fs.save_plan(task_id, {"task_id": task_id, "user_request": user_request, "todo": [i.dict() for i in todo_mgr.items]})
        logger.log_decision("Planner", f"Created Todo plan with {len(todo_mgr.items)} steps for task {task_id}.")
        return task_id, todo_mgr

    def execute_plan(self, task_id: str, user_request: str) -> Dict[str, Any]:
        """Orchestrate execution of plan step-by-step with specialized subagents and parallel sweeps."""
        _, todo_mgr = self.plan_task(user_request)
        self.db.update_task_status(task_id, "IN_PROGRESS")

        subagent_outputs = {}

        # 1. Execute initial Parallel Audit Sweep (RepoAnalyzer + SecurityAgent)
        logger.log_delegation("Planner", "ParallelSweep", "Launching initial repository & security audit")
        parallel_agents = [
            (self.subagents["RepoAnalyzer"], f"Analyze workspace structure for: {user_request}"),
            (self.subagents["SecurityAgent"], "Audit codebase for secrets and static AST vulnerabilities.")
        ]
        p_results = execute_subagents_parallel(parallel_agents)
        subagent_outputs.update(p_results)
        
        todo_mgr.update_status("1", TodoStatus.COMPLETED, result_notes="Parallel analysis sweep completed.")
        if "2" in [i.id for i in todo_mgr.items]:
            todo_mgr.update_status("2", TodoStatus.COMPLETED, result_notes="Security scan completed.")

        # 2. Sequential execution of remaining todo items
        pending = todo_mgr.get_pending_items()
        for item in pending:
            agent_name = item.assigned_agent or "FeatureBuilder"
            agent = self.subagents.get(agent_name, self.subagents["FeatureBuilder"])
            
            logger.log_delegation("Planner", agent_name, f"Task Item {item.id}: {item.description}")
            todo_mgr.update_status(item.id, TodoStatus.IN_PROGRESS)

            # Log step in DB
            self.db.log_step(StepRecord(
                step_id=f"step_{uuid.uuid4().hex[:8]}",
                task_id=task_id,
                agent_name=agent_name,
                action_type="DELEGATION",
                details=item.description
            ))

            result = agent.run(f"User Request: {user_request}\nTask item: {item.description}")
            subagent_outputs[agent_name] = result

            if result["status"] == "SUCCESS":
                todo_mgr.update_status(item.id, TodoStatus.COMPLETED, result_notes=f"Subagent '{agent_name}' completed successfully.")
            else:
                todo_mgr.update_status(item.id, TodoStatus.FAILED, result_notes=result.get("content", "Error"))

        summary_md = [
            f"# Execution Report for Task `{task_id}`",
            f"**User Request**: {user_request}\n",
            "## Progress Summary",
            todo_mgr.to_summary_markdown(),
            "\n## Subagent Output Highlights"
        ]
        for name, res in subagent_outputs.items():
            summary_md.append(f"### {name}\n{res.get('content', '')[:300]}...\n")

        final_summary = "\n".join(summary_md)
        self.db.update_task_status(task_id, "COMPLETED", result_summary=final_summary)
        return {
            "task_id": task_id,
            "status": "COMPLETED",
            "todo_list": [i.dict() for i in todo_mgr.items],
            "subagent_outputs": subagent_outputs,
            "final_summary": final_summary
        }
