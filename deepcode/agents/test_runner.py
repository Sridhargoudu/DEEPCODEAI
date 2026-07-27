"""
Test Runner Subagent.
Executes unit tests, integration tests, linters, formatters, collects failures, and calculates coverage statistics.
"""

from deepcode.agents.base import BaseSubagent
from deepcode.tools.testing_tools import run_pytest, run_maven, run_gradle, run_npm, run_lint, run_formatter
from deepcode.tools.filesystem_tools import save_logs
from deepcode.tools.interpreter_tools import python_interpreter

SYSTEM_PROMPT = """You are the Test Runner Agent for DeepCode AI.
Your responsibilities:
1. Execute project test suites (pytest, npm test, maven, gradle).
2. Execute code linters (ruff/flake8) and formatters (black).
3. Collect failure tracebacks and summarize test execution results.
4. Calculate exact test coverage and pass metrics using python_interpreter.
5. Save raw execution logs with save_logs.
"""

def create_test_runner() -> BaseSubagent:
    return BaseSubagent(
        name="TestRunner",
        system_prompt=SYSTEM_PROMPT,
        tools=[run_pytest, run_maven, run_gradle, run_npm, run_lint, run_formatter, save_logs, python_interpreter]
    )
