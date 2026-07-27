"""
FilesystemBackend for DeepCode AI.
Handles file-based persistence for plans, patches, reviews, reports, documentation, release notes, and raw execution logs.
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional
from deepcode.config import get_settings

class FilesystemBackend:
    """Provides structured storage access to disk artifacts created during agent execution."""

    def __init__(self, base_dir: Optional[str] = None):
        settings = get_settings()
        self.base_dir = Path(base_dir or settings.filesystem_path)
        self.plans_dir = self.base_dir / "plans"
        self.patches_dir = self.base_dir / "patches"
        self.reviews_dir = self.base_dir / "reviews"
        self.reports_dir = self.base_dir / "reports"
        self.docs_dir = self.base_dir / "docs"
        self.logs_dir = self.base_dir / "logs"

        # Ensure all directory structures exist
        for d in [self.plans_dir, self.patches_dir, self.reviews_dir, self.reports_dir, self.docs_dir, self.logs_dir]:
            d.mkdir(parents=True, exist_ok=True)

    def save_plan(self, task_id: str, plan_data: Dict[str, Any]) -> str:
        """Persist structured task plan to JSON file."""
        file_path = self.plans_dir / f"plan_{task_id}.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(plan_data, f, indent=2)
        return str(file_path)

    def load_plan(self, task_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve task plan from JSON file."""
        file_path = self.plans_dir / f"plan_{task_id}.json"
        if file_path.exists():
            with open(file_path, "r", encoding="utf-8") as f:
                return json.load(f)
        return None

    def save_patch(self, task_id: str, patch_content: str, patch_name: str = "changes") -> str:
        """Save git diff or code patch to disk."""
        file_path = self.patches_dir / f"{task_id}_{patch_name}.patch"
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(patch_content)
        return str(file_path)

    def save_review(self, task_id: str, review_markdown: str) -> str:
        """Save code review report to disk."""
        file_path = self.reviews_dir / f"review_{task_id}.md"
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(review_markdown)
        return str(file_path)

    def save_report(self, report_name: str, data: Dict[str, Any]) -> str:
        """Save structured report (e.g. security scan or test summary)."""
        file_path = self.reports_dir / f"{report_name}.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        return str(file_path)

    def save_log(self, log_name: str, content: str) -> str:
        """Save raw stdout/stderr log output."""
        file_path = self.logs_dir / f"{log_name}.log"
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        return str(file_path)

    def read_artifact(self, category: str, filename: str) -> Optional[str]:
        """Read arbitrary saved artifact from target storage category."""
        target_dir = self.base_dir / category
        file_path = target_dir / filename
        if file_path.exists():
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()
        return None
