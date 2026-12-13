"""
SQLite metadata database manager for DeepCode AI.
Handles storage and retrieval of tasks, step history, and approval audit trails.
"""

import os
import sqlite3
from pathlib import Path
from typing import List, Optional
from deepcode.config import get_settings
from deepcode.db.models import TaskRecord, StepRecord, ApprovalAuditRecord

class DatabaseManager:
    """Manages SQLite database connections and metadata persistence operations."""

    def __init__(self, db_path: Optional[str] = None):
        settings = get_settings()
        self.db_path = Path(db_path or settings.sqlite_db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_db()

    def get_connection(self) -> sqlite3.Connection:
        """Get SQLite connection with dictionary row format."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self) -> None:
        """Create database tables if they do not exist."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    task_id TEXT PRIMARY KEY,
                    description TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    result_summary TEXT
                );
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS steps (
                    step_id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL,
                    agent_name TEXT NOT NULL,
                    action_type TEXT NOT NULL,
                    details TEXT NOT NULL,
                    status TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    FOREIGN KEY(task_id) REFERENCES tasks(task_id)
                );
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS approval_audits (
                    audit_id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL,
                    action_name TEXT NOT NULL,
                    action_details TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    reason TEXT,
                    timestamp TEXT NOT NULL,
                    FOREIGN KEY(task_id) REFERENCES tasks(task_id)
                );
            """)
            conn.commit()

    def create_task(self, task: TaskRecord) -> TaskRecord:
        """Insert a new task record into the database."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO tasks (task_id, description, status, created_at, updated_at, result_summary)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (task.task_id, task.description, task.status, task.created_at, task.updated_at, task.result_summary)
            )
            conn.commit()
        return task

    def update_task_status(self, task_id: str, status: str, result_summary: Optional[str] = None) -> None:
        """Update status and summary for a task."""
        from datetime import datetime
        now = datetime.utcnow().isoformat()
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE tasks
                SET status = ?, updated_at = ?, result_summary = COALESCE(?, result_summary)
                WHERE task_id = ?
                """,
                (status, now, result_summary, task_id)
            )
            conn.commit()

    def get_task(self, task_id: str) -> Optional[TaskRecord]:
        """Fetch task record by task_id."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM tasks WHERE task_id = ?", (task_id,))
            row = cursor.fetchone()
            if row:
                return TaskRecord(**dict(row))
        return None

    def list_tasks(self, limit: int = 50) -> List[TaskRecord]:
        """Return recent task records ordered by creation time descending."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM tasks ORDER BY created_at DESC LIMIT ?",
                (limit,),
            )
            rows = cursor.fetchall()
            return [TaskRecord(**dict(row)) for row in rows]

    def log_step(self, step: StepRecord) -> StepRecord:
        """Insert a new subagent step record."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO steps (step_id, task_id, agent_name, action_type, details, status, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (step.step_id, step.task_id, step.agent_name, step.action_type, step.details, step.status, step.timestamp)
            )
            conn.commit()
        return step

    def get_task_steps(self, task_id: str) -> List[StepRecord]:
        """Retrieve all step records for a given task."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM steps WHERE task_id = ? ORDER BY timestamp ASC", (task_id,))
            rows = cursor.fetchall()
            return [StepRecord(**dict(row)) for row in rows]

    def log_approval_audit(self, audit: ApprovalAuditRecord) -> ApprovalAuditRecord:
        """Record human approval or rejection in the audit trail."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO approval_audits (audit_id, task_id, action_name, action_details, decision, reason, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (audit.audit_id, audit.task_id, audit.action_name, audit.action_details, audit.decision, audit.reason, audit.timestamp)
            )
            conn.commit()
        return audit
