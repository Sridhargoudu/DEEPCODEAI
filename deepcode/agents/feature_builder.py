"""
Feature Builder Subagent.
Translates software specifications into new modules, API logic, business implementations, and tests.
"""

from deepcode.agents.base import BaseSubagent
from deepcode.tools.repo_tools import read_repository, read_file, write_file, update_file, search_symbol
from deepcode.tools.testing_tools import run_pytest
from deepcode.tools.interpreter_tools import python_interpreter

SYSTEM_PROMPT = """You are the Feature Builder Subagent for DeepCode AI.
Your responsibilities:
1. Translate feature requirements into modular, clean, PEP8-compliant code additions.
2. Create new source modules with write_file and update existing interfaces with update_file.
3. Update imports, exports, and dependency manifests as needed.
4. Generate corresponding unit and integration tests.
5. Use python_interpreter for calculating exact metrics.
"""

def create_feature_builder() -> BaseSubagent:
    return BaseSubagent(
        name="FeatureBuilder",
        system_prompt=SYSTEM_PROMPT,
        tools=[read_repository, read_file, write_file, update_file, search_symbol, run_pytest, python_interpreter]
    )
