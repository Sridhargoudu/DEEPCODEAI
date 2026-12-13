"""
Skill Playbook Loader for DeepCode AI.
Discovers, parses, and serves Markdown playbooks from the repository's `skills/` directory
so agents, planner orchestration, REST API, and frontend IDE all share the same source of truth.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Optional
from pydantic import BaseModel

# Mapping from skill file stem to its primary subagent and slash command
_SKILL_METADATA: Dict[str, Dict[str, str]] = {
    "repository_analysis": {
        "agent": "RepoAnalyzer",
        "command": "/analyze",
        "prompt": "Execute the Repository Analysis playbook on the active workspace and summarize architecture, frameworks, and key entry points.",
    },
    "bug_fix": {
        "agent": "BugFixer",
        "command": "/fix",
        "prompt": "Execute the Bug Fix playbook: reproduce failing behavior, isolate root cause, apply a minimal patch, verify tests, and save patch artifact.",
    },
    "feature_development": {
        "agent": "FeatureBuilder",
        "command": "/feature",
        "prompt": "Execute the Feature Development playbook: analyze architecture, plan modules, implement cleanly with tests, review, and update docs.",
    },
    "security_review": {
        "agent": "SecurityAgent",
        "command": "/security",
        "prompt": "Execute the Security Review playbook: run secret_scan, static_analysis, and scan_dependencies, then save a structured security report.",
    },
    "testing": {
        "agent": "TestRunner",
        "command": "/test",
        "prompt": "Execute the Testing playbook: detect test runners, execute test suite/linters/formatters, analyze failures, and save logs.",
    },
    "code_review": {
        "agent": "CodeReviewer",
        "command": "/review",
        "prompt": "Execute the Code Review playbook: inspect git diff across bugs, security, performance, and architecture, save review report, and issue verdict.",
    },
    "documentation": {
        "agent": "DocWriter",
        "command": "/docs",
        "prompt": "Execute the Documentation playbook: update README, API docs, and CHANGELOG to stay synchronized with code changes.",
    },
    "dependency_updates": {
        "agent": "SecurityAgent",
        "command": "/deps",
        "prompt": "Execute the Dependency Updates playbook: inspect manifests, scan dependencies for CVEs, plan safe upgrades, and verify with tests.",
    },
    "release_preparation": {
        "agent": "GitHubAgent",
        "command": "/release",
        "prompt": "Execute the Release Preparation playbook: verify tests and security scan, prepare CHANGELOG release notes, check git status, and draft PR (with approval).",
    },
}


class SkillDefinition(BaseModel):
    """Structured representation of a Markdown skill playbook."""

    id: str
    title: str
    purpose: str
    command: str
    primary_agent: str
    default_prompt: str
    workflow_steps: List[str]
    content: str
    file_path: str


def _default_skills_dir() -> Path:
    return Path(__file__).resolve().parents[2] / "skills"


def _parse_skill_file(path: Path) -> SkillDefinition:
    raw = path.read_text(encoding="utf-8", errors="replace")
    skill_id = path.stem

    # Extract title from first `# ` heading
    title_match = re.search(r"^#\s+(?:Skill:\s*)?(.+)$", raw, flags=re.MULTILINE)
    title = title_match.group(1).strip() if title_match else skill_id.replace("_", " ").title()

    # Extract Purpose section
    purpose = ""
    purpose_match = re.search(r"##\s+Purpose\s*\n+(.+?)(?=\n##\s+|\Z)", raw, flags=re.DOTALL)
    if purpose_match:
        purpose = " ".join(line.strip() for line in purpose_match.group(1).splitlines() if line.strip())

    # Extract numbered workflow steps
    workflow_steps: List[str] = []
    wf_match = re.search(r"##\s+Workflow\s*\n+(.+?)(?=\n##\s+|\Z)", raw, flags=re.DOTALL)
    if wf_match:
        for line in wf_match.group(1).splitlines():
            step_match = re.match(r"^\d+\.\s+\*\*(.+?)\*\*:?", line.strip())
            if step_match:
                workflow_steps.append(step_match.group(1).strip())

    meta = _SKILL_METADATA.get(skill_id, {})
    return SkillDefinition(
        id=skill_id,
        title=title,
        purpose=purpose or f"Playbook for {title}.",
        command=meta.get("command", f"/{skill_id}"),
        primary_agent=meta.get("agent", "FeatureBuilder"),
        default_prompt=meta.get("prompt", f"Execute the {title} playbook."),
        workflow_steps=workflow_steps,
        content=raw,
        file_path=str(path),
    )


def list_skills(skills_dir: Optional[Path] = None) -> List[SkillDefinition]:
    """Discover and return all skill playbooks sorted alphabetically by ID."""
    target = skills_dir or _default_skills_dir()
    if not target.exists():
        return []
    return [_parse_skill_file(p) for p in sorted(target.glob("*.md"))]


def get_skill(skill_id: str, skills_dir: Optional[Path] = None) -> Optional[SkillDefinition]:
    """Look up a single skill definition by ID (or slash command)."""
    key = skill_id.strip().lstrip("/").lower()
    for skill in list_skills(skills_dir=skills_dir):
        if skill.id.lower() == key or skill.command.lstrip("/").lower() == key:
            return skill
    return None


def get_skill_prompt(skill_id: str, skills_dir: Optional[Path] = None) -> str:
    """Return formatted playbook instructions ready for injection into agent prompts."""
    skill = get_skill(skill_id, skills_dir=skills_dir)
    if not skill:
        return ""
    return f"\n\n--- ACTIVE SKILL PLAYBOOK: {skill.title} ---\n{skill.content.strip()}\n--- END SKILL PLAYBOOK ---\n"
