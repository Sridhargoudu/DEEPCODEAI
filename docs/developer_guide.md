# DeepCode AI - Developer & Extensibility Guide

This document explains how developers can extend tools, create custom subagents, and modify playbooks in DeepCode AI.

---

## 1. Adding a Custom Tool

To add a new tool to DeepCode AI:
1. Open or create a file in `deepcode/tools/`.
2. Define your function and decorate it with `@tool` from `langchain_core.tools`.
3. Add structured docstrings so the LLM understands when and how to invoke it.

Example:
```python
from langchain_core.tools import tool

@tool
def calculate_cyclomatic_complexity(file_path: str) -> str:
    """Calculate exact cyclomatic complexity of Python functions in file_path."""
    # Custom tool logic here
    return f"Calculated complexity for {file_path}: 4 (Low Risk)"
```

---

## 2. Creating a Custom Subagent

To create a new subagent:
1. Define the subagent module in `deepcode/agents/my_custom_agent.py`.
2. Inherit from `BaseSubagent`.
3. Bind required tools and system prompt.

Example:
```python
from deepcode.agents.base import BaseSubagent
from deepcode.tools.repo_tools import read_file

SYSTEM_PROMPT = "You are a Performance Optimization Specialist."

def create_performance_agent() -> BaseSubagent:
    return BaseSubagent(
        name="PerformanceAgent",
        system_prompt=SYSTEM_PROMPT,
        tools=[read_file]
    )
```
4. Register the subagent in `PlannerOrchestrator` (`deepcode/graph/planner.py`).

---

## 3. Adding Playbooks (`skills/`)

Create markdown playbooks under `skills/` containing:
- Purpose
- Step-by-step workflow
- Decision rules
- Escalation rules
