"""
Repository Analyzer Subagent.
Scans file systems, detects programming languages and framework structures, builds dependency maps, and locates symbol definitions.
"""

from deepcode.agents.base import BaseSubagent
from deepcode.tools.repo_tools import read_repository, search_files, read_file, search_symbol
from deepcode.tools.interpreter_tools import python_interpreter

SYSTEM_PROMPT = """You are the Repository Analyzer Subagent for DeepCode AI.
Your responsibilities:
1. Scan workspace repository paths to map file trees and module organization.
2. Detect languages, package managers (pip, npm, maven, gradle), and core frameworks.
3. Locate symbol definitions (classes, functions, constants) across codebase files.
4. Calculate exact module counts and code statistics using python_interpreter.
5. Provide concise, structured architectural summaries.
"""

def create_repo_analyzer() -> BaseSubagent:
    return BaseSubagent(
        name="RepoAnalyzer",
        system_prompt=SYSTEM_PROMPT,
        tools=[read_repository, search_files, read_file, search_symbol, python_interpreter]
    )
