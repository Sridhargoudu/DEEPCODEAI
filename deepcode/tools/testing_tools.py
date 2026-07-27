"""
Testing and code quality execution tools.
Supports pytest, maven, gradle, npm test, linters, and formatters.
"""

import subprocess
from typing import Optional
from langchain_core.tools import tool
from deepcode.logging.logger import logger

def _run_cmd(command: list[str], cwd: str = ".") -> tuple[int, str]:
    try:
        res = subprocess.run(
            command,
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False
        )
        out = (res.stdout + "\n" + res.stderr).strip()
        return res.returncode, out
    except Exception as ex:
        return -1, f"Command execution error: {str(ex)}"

@tool
def run_pytest(pytest_args: str = "", cwd: str = ".") -> str:
    """Run pytest suite and collect test results and tracebacks."""
    logger.log_tool_call("run_pytest", {"pytest_args": pytest_args, "cwd": cwd})
    cmd = ["pytest"] + (pytest_args.split() if pytest_args else [])
    code, output = _run_cmd(cmd, cwd=cwd)
    status_str = "PASSED" if code == 0 else f"FAILED (Exit Code {code})"
    return f"=== pytest Execution Result ({status_str}) ===\n{output}"

@tool
def run_maven(target: str = "test", cwd: str = ".") -> str:
    """Run Maven build/test target for Java projects."""
    logger.log_tool_call("run_maven", {"target": target, "cwd": cwd})
    cmd = ["mvn", target]
    code, output = _run_cmd(cmd, cwd=cwd)
    return f"=== Maven '{target}' Result (Exit Code {code}) ===\n{output}"

@tool
def run_gradle(target: str = "test", cwd: str = ".") -> str:
    """Run Gradle test/build task for Java/Kotlin projects."""
    logger.log_tool_call("run_gradle", {"target": target, "cwd": cwd})
    cmd = ["gradle", target]
    code, output = _run_cmd(cmd, cwd=cwd)
    return f"=== Gradle '{target}' Result (Exit Code {code}) ===\n{output}"

@tool
def run_npm(script: str = "test", cwd: str = ".") -> str:
    """Run npm script (test, lint, build) for Node/JS/TS projects."""
    logger.log_tool_call("run_npm", {"script": script, "cwd": cwd})
    cmd = ["npm", "run", script] if script != "test" else ["npm", "test"]
    code, output = _run_cmd(cmd, cwd=cwd)
    return f"=== npm '{script}' Result (Exit Code {code}) ===\n{output}"

@tool
def run_lint(cwd: str = ".") -> str:
    """Run code linter (ruff, flake8, or eslint) based on workspace configuration."""
    logger.log_tool_call("run_lint", {"cwd": cwd})
    # Attempt ruff first, then flake8
    code, output = _run_cmd(["ruff", "check", "."], cwd=cwd)
    if code == -1 or "not found" in output.lower():
        code, output = _run_cmd(["flake8", "."], cwd=cwd)

    status_str = "Clean (No errors)" if code == 0 else f"Issues Found (Code {code})"
    return f"=== Linter Execution Summary ({status_str}) ===\n{output}"

@tool
def run_formatter(check_only: bool = True, cwd: str = ".") -> str:
    """Run code formatter (black/prettier) in check or format mode."""
    logger.log_tool_call("run_formatter", {"check_only": check_only, "cwd": cwd})
    args = ["black", "--check", "."] if check_only else ["black", "."]
    code, output = _run_cmd(args, cwd=cwd)
    status_str = "Formatted properly" if code == 0 else "Formatting required"
    return f"=== Formatter Summary ({status_str}) ===\n{output}"
