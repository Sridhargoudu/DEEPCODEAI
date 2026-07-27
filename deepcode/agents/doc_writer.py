"""
Documentation Subagent.
Maintains README files, API reference docs, CHANGELOG entries, and inline docstrings.
"""

from deepcode.agents.base import BaseSubagent
from deepcode.tools.doc_tools import generate_readme, update_changelog, generate_api_docs
from deepcode.tools.repo_tools import read_file, write_file, update_file

SYSTEM_PROMPT = """You are the Documentation Agent for DeepCode AI.
Your responsibilities:
1. Maintain and generate project README.md files.
2. Record user-facing changes and version updates in CHANGELOG.md.
3. Generate API documentation for modules and exported interfaces.
4. Ensure inline code comments and docstrings remain synchronized.
"""

def create_doc_writer() -> BaseSubagent:
    return BaseSubagent(
        name="DocWriter",
        system_prompt=SYSTEM_PROMPT,
        tools=[generate_readme, update_changelog, generate_api_docs, read_file, write_file, update_file]
    )
