"""
Planner & Orchestrator Node for DeepCode AI.
Decomposes complex requests into Todo plans, injects matching skill playbooks,
delegates work across specialized subagents, and streams real-time lifecycle events.
"""

import uuid
from typing import Any, Callable, Dict, List, Optional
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
from deepcode.skills import get_skill, get_skill_prompt
from deepcode.logging.logger import logger

EventCallback = Callable[[str, Dict[str, Any]], None]


class PlannerOrchestrator:
    """Master Planner coordinating specialized subagents, skills, and real-time task execution."""

    def __init__(self, approval_manager: Optional[ApprovalManager] = None):
        self.db = DatabaseManager()
        self.fs = FilesystemBackend()
        self.approval = approval_manager or ApprovalManager(db_manager=self.db)

        # Subagent Registry (all 8 specialized subagents)
        self.subagents = {
            "RepoAnalyzer": create_repo_analyzer(),
            "GitHubAgent": create_github_agent(),
            "BugFixer": create_bug_fixer(),
            "FeatureBuilder": create_feature_builder(),
            "DocWriter": create_doc_writer(),
            "TestRunner": create_test_runner(),
            "SecurityAgent": create_security_agent(),
            "CodeReviewer": create_code_reviewer(),
        }

    def _emit(self, callback: Optional[EventCallback], event_type: str, payload: Dict[str, Any]) -> None:
        if callback:
            try:
                callback(event_type, payload)
            except Exception as ex:
                logger.log_failure("Planner", f"Event callback error ({event_type}): {ex}")

    def _build_todo_manager(self, user_request: str, skill_id: Optional[str] = None) -> TodoListManager:
        """Build a TodoListManager dynamically from user prompt and optional skill playbook."""
        todo_mgr = TodoListManager()
        req_lower = user_request.lower()

        if skill_id:
            skill = get_skill(skill_id)
            if skill and skill.workflow_steps:
                for idx, step_name in enumerate(skill.workflow_steps, start=1):
                    todo_mgr.add_item(
                        str(idx),
                        step_name,
                        assigned_agent=skill.primary_agent,
                    )
                return todo_mgr

        # Always start with repository analysis
        todo_mgr.add_item("1", "Scan repository and analyze architecture", assigned_agent="RepoAnalyzer")

        if any(k in req_lower for k in ("security", "audit", "scan", "cve", "secret", "vulnerability")):
            todo_mgr.add_item("2", "Run security secrets & static AST scan", assigned_agent="SecurityAgent")

        if any(k in req_lower for k in ("dependency", "dependencies", "upgrade", "bump", "outdated")):
            todo_mgr.add_item("2b", "Audit and update project dependencies", assigned_agent="SecurityAgent")

        if any(k in req_lower for k in ("fix", "bug", "issue", "error", "traceback", "failing")):
            todo_mgr.add_item("3", "Perform root cause analysis and apply bug fix", assigned_agent="BugFixer")
        elif any(k in req_lower for k in ("feature", "create", "build", "implement", "add", "refactor")):
            todo_mgr.add_item("3", "Implement requested feature and tests", assigned_agent="FeatureBuilder")

        if any(k in req_lower for k in ("release", "pull request", "pr ", "github", "changelog")):
            todo_mgr.add_item("3b", "Prepare GitHub issue/PR & release notes", assigned_agent="GitHubAgent")

        todo_mgr.add_item("4", "Execute test suite & linter checks", assigned_agent="TestRunner")
        todo_mgr.add_item("5", "Conduct code review on git changes", assigned_agent="CodeReviewer")
        todo_mgr.add_item("6", "Update project documentation & release notes", assigned_agent="DocWriter")
        return todo_mgr

    def plan_task(self, user_request: str, skill_id: Optional[str] = None) -> tuple[str, TodoListManager]:
        """Create task record in DB and initialize Todo plan."""
        task_id = f"task_{uuid.uuid4().hex[:8]}"
        self.db.create_task(TaskRecord(task_id=task_id, description=user_request))

        todo_mgr = self._build_todo_manager(user_request, skill_id=skill_id)

        # Save plan artifact in FilesystemBackend
        self.fs.save_plan(
            task_id,
            {
                "task_id": task_id,
                "user_request": user_request,
                "skill_id": skill_id,
                "todo": [i.dict() for i in todo_mgr.items],
            },
        )
        logger.log_decision("Planner", f"Created Todo plan with {len(todo_mgr.items)} steps for task {task_id}.")
        return task_id, todo_mgr

    def _load_or_create_todo(
        self,
        task_id: str,
        user_request: str,
        todo_mgr: Optional[TodoListManager],
        skill_id: Optional[str],
    ) -> TodoListManager:
        if todo_mgr is not None:
            return todo_mgr
        saved_plan = self.fs.load_plan(task_id)
        if saved_plan and saved_plan.get("todo"):
            mgr = TodoListManager()
            for raw in saved_plan["todo"]:
                mgr.items.append(TodoItem(**raw))
            return mgr
        return self._build_todo_manager(user_request, skill_id=skill_id)

    def execute_plan(
        self,
        task_id: str,
        user_request: str,
        todo_mgr: Optional[TodoListManager] = None,
        skill_id: Optional[str] = None,
        workspace_path: Optional[str] = None,
        event_callback: Optional[EventCallback] = None,
    ) -> Dict[str, Any]:
        """Orchestrate execution of an existing planned task without creating duplicate DB rows."""
        mgr = self._load_or_create_todo(task_id, user_request, todo_mgr, skill_id)

        # Ensure task record exists (supports callers like DeepAgentRunnable.invoke())
        if not self.db.get_task(task_id):
            self.db.create_task(TaskRecord(task_id=task_id, description=user_request))
        self.db.update_task_status(task_id, "IN_PROGRESS")

        skill_context = get_skill_prompt(skill_id) if skill_id else ""
        ws_context = f"\nActive Workspace Directory: {workspace_path}\n" if workspace_path else ""
        subagent_outputs: Dict[str, Any] = {}

        # 1. Execute initial Parallel Audit Sweep (RepoAnalyzer + SecurityAgent) when not a custom skill run
        if not skill_id:
            self._emit(event_callback, "agent:started", {"task_id": task_id, "agent": "RepoAnalyzer", "step_id": "1"})
            self._emit(event_callback, "agent:started", {"task_id": task_id, "agent": "SecurityAgent", "step_id": "2"})
            logger.log_delegation("Planner", "ParallelSweep", "Launching initial repository & security audit")
            self._emit(
                event_callback,
                "agent:log",
                {"task_id": task_id, "agent": "Planner", "message": "Launching parallel RepoAnalyzer + SecurityAgent sweep..."},
            )
            parallel_agents = [
                (self.subagents["RepoAnalyzer"], f"Analyze workspace structure for: {user_request}{ws_context}"),
                (self.subagents["SecurityAgent"], f"Audit codebase for secrets and static AST vulnerabilities.{ws_context}"),
            ]
            p_results = execute_subagents_parallel(parallel_agents)
            subagent_outputs.update(p_results)

            for ag_name in ("RepoAnalyzer", "SecurityAgent"):
                res = p_results.get(ag_name, {})
                self._emit(
                    event_callback,
                    "agent:completed",
                    {
                        "task_id": task_id,
                        "agent": ag_name,
                        "status": res.get("status", "SUCCESS"),
                        "content": res.get("content", ""),
                        "tool_results": res.get("tool_results", []),
                        "metrics": res.get("metrics", {}),
                    },
                )

            if "1" in [i.id for i in mgr.items]:
                mgr.update_status("1", TodoStatus.COMPLETED, result_notes="Parallel analysis sweep completed.")
            if "2" in [i.id for i in mgr.items]:
                mgr.update_status("2", TodoStatus.COMPLETED, result_notes="Security scan completed.")
            self._emit(event_callback, "todo:updated", {"task_id": task_id, "todo": [i.dict() for i in mgr.items]})

        # 2. Sequential execution of remaining pending todo items
        pending = mgr.get_pending_items()
        for item in pending:
            agent_name = item.assigned_agent or "FeatureBuilder"
            agent = self.subagents.get(agent_name, self.subagents["FeatureBuilder"])

            logger.log_delegation("Planner", agent_name, f"Task Item {item.id}: {item.description}")
            mgr.update_status(item.id, TodoStatus.IN_PROGRESS)
            self._emit(event_callback, "todo:updated", {"task_id": task_id, "todo": [i.dict() for i in mgr.items]})
            self._emit(event_callback, "agent:started", {"task_id": task_id, "agent": agent_name, "step_id": item.id})
            self._emit(
                event_callback,
                "agent:log",
                {"task_id": task_id, "agent": agent_name, "message": f"Step #{item.id}: {item.description}"},
            )

            # Log step in DB
            self.db.log_step(
                StepRecord(
                    step_id=f"step_{uuid.uuid4().hex[:8]}",
                    task_id=task_id,
                    agent_name=agent_name,
                    action_type="DELEGATION",
                    details=item.description,
                )
            )

            prompt = f"User Request: {user_request}{ws_context}\nTask item: {item.description}{skill_context}"
            result = agent.run(prompt)
            subagent_outputs[f"{agent_name}#{item.id}" if skill_id else agent_name] = result

            if result["status"] == "SUCCESS":
                mgr.update_status(
                    item.id,
                    TodoStatus.COMPLETED,
                    result_notes=f"Subagent '{agent_name}' completed successfully.",
                )
            else:
                mgr.update_status(
                    item.id,
                    TodoStatus.FAILED,
                    result_notes=result.get("content", "Error"),
                )

            self._emit(
                event_callback,
                "agent:completed",
                {
                    "task_id": task_id,
                    "agent": agent_name,
                    "step_id": item.id,
                    "status": result["status"],
                    "content": result.get("content", ""),
                    "tool_results": result.get("tool_results", []),
                    "metrics": result.get("metrics", {}),
                },
            )
            # Notify IDE to refresh file tree whenever an agent edits or creates files
            file_tools = {"write_file", "update_file", "delete_file"}
            if any(tr.get("tool") in file_tools for tr in (result.get("tool_results") or [])):
                self._emit(
                    event_callback,
                    "workspace:file_changed",
                    {
                        "task_id": task_id,
                        "agent": agent_name,
                        "tools": sorted({tr["tool"] for tr in result.get("tool_results", []) if tr.get("tool") in file_tools}),
                    },
                )
            self._emit(event_callback, "todo:updated", {"task_id": task_id, "todo": [i.dict() for i in mgr.items]})

        # Build concise, structured report (full per-agent outputs already streamed in real time)
        completed_count = sum(1 for i in mgr.items if i.status == TodoStatus.COMPLETED)
        failed_count = sum(1 for i in mgr.items if i.status == TodoStatus.FAILED)
        tools_executed = []
        for name, res in subagent_outputs.items():
            for tr in res.get("tool_results", []) or []:
                tools_executed.append({"agent": name, "tool": tr.get("tool", ""), "output": str(tr.get("output", ""))[:600]})

        summary_lines = [
            f"Task `{task_id}` finished: {completed_count}/{len(mgr.items)} steps completed"
            + (f", {failed_count} failed." if failed_count else "."),
        ]
        if tools_executed:
            tool_names = sorted({t["tool"] for t in tools_executed if t["tool"]})
            summary_lines.append(f"Tools executed: {', '.join(f'`{t}`' for t in tool_names)}")

        final_summary = "\n".join(summary_lines)
        self.db.update_task_status(task_id, "COMPLETED", result_summary=final_summary)
        self.fs.save_plan(
            task_id,
            {
                "task_id": task_id,
                "user_request": user_request,
                "skill_id": skill_id,
                "todo": [i.dict() for i in mgr.items],
            },
        )
        return {
            "task_id": task_id,
            "status": "COMPLETED",
            "todo_list": [i.dict() for i in mgr.items],
            "tools_executed": tools_executed,
            "subagent_outputs": subagent_outputs,
            "final_summary": final_summary,
        }
