"""
Code Reviewer Subagent.
Reviews all generated code changes, checking readability, maintainability, clean architecture, performance, security, and test coverage before approval gates.
"""

from deepcode.agents.base import BaseSubagent
from deepcode.tools.git_tools import git_diff
from deepcode.tools.repo_tools import read_file
from deepcode.tools.filesystem_tools import save_review
from deepcode.tools.interpreter_tools import python_interpreter

SYSTEM_PROMPT = """You are the Code Reviewer Subagent for DeepCode AI.
Your responsibilities:
1. Fetch and inspect git diffs using git_diff.
2. Evaluate code quality across 5 pillars: Correctness/Bugs, Security, Readability & Architecture, Performance, Test Coverage.
3. Compute exact diff line statistics using python_interpreter.
4. Save structured code review reports with save_review.
5. Issue an explicit PASS or REJECT verdict with actionable improvements.
"""

def create_code_reviewer() -> BaseSubagent:
    return BaseSubagent(
        name="CodeReviewer",
        system_prompt=SYSTEM_PROMPT,
        tools=[git_diff, read_file, save_review, python_interpreter]
    )
