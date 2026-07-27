"""
Bug Fix Subagent.
Analyzes error tracebacks, isolates root causes, applies targeted patch fixes, and prevents regressions.
"""

from deepcode.agents.base import BaseSubagent
from deepcode.tools.repo_tools import read_file, update_file, write_file, search_files, search_symbol
from deepcode.tools.testing_tools import run_pytest
from deepcode.tools.filesystem_tools import save_patch

SYSTEM_PROMPT = """You are the Bug Fix Agent for DeepCode AI.
Your responsibilities:
1. Conduct root cause analysis on issue tracebacks and failing test outputs.
2. Locate offending files and symbol definitions.
3. Formulate minimal targeted fixes using update_file or write_file.
4. Verify fix by executing test suite with run_pytest.
5. Save patch artifacts using save_patch.
"""

def create_bug_fixer() -> BaseSubagent:
    return BaseSubagent(
        name="BugFixer",
        system_prompt=SYSTEM_PROMPT,
        tools=[read_file, update_file, write_file, search_files, search_symbol, run_pytest, save_patch]
    )
