"""
Git control tools for inspecting and managing repository version control.
"""

import subprocess
from typing import Optional
from langchain_core.tools import tool
from deepcode.logging.logger import logger

def _run_git(args: list[str], cwd: str = ".") -> tuple[int, str]:
    try:
        res = subprocess.run(
            ["git"] + args,
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False
        )
        output = res.stdout if res.returncode == 0 else res.stderr
        return res.returncode, output.strip()
    except Exception as ex:
        return -1, f"Git execution error: {str(ex)}"

@tool
def git_status(cwd: str = ".") -> str:
    """Check working tree status of the git repository."""
    logger.log_tool_call("git_status", {"cwd": cwd})
    code, output = _run_git(["status"], cwd=cwd)
    return output if code == 0 else f"Git Status Error: {output}"

@tool
def git_diff(staged: bool = False, cwd: str = ".") -> str:
    """Inspect current unstaged or staged git diff changes."""
    logger.log_tool_call("git_diff", {"staged": staged, "cwd": cwd})
    args = ["diff", "--cached"] if staged else ["diff"]
    code, output = _run_git(args, cwd=cwd)
    if not output:
        return "No git diff changes detected."
    return output

@tool
def git_branch(cwd: str = ".") -> str:
    """List git branches and display active branch."""
    logger.log_tool_call("git_branch", {"cwd": cwd})
    code, output = _run_git(["branch", "-a"], cwd=cwd)
    return output if code == 0 else f"Git Branch Error: {output}"

@tool
def git_commit(message: str, cwd: str = ".") -> str:
    """Stage all modified files and commit with specified commit message."""
    logger.log_tool_call("git_commit", {"message": message, "cwd": cwd})
    # Stage all files first
    code_add, out_add = _run_git(["add", "-A"], cwd=cwd)
    if code_add != 0:
        return f"Failed to stage files: {out_add}"

    code_commit, out_commit = _run_git(["commit", "-m", message], cwd=cwd)
    return out_commit if code_commit == 0 else f"Git Commit Failure: {out_commit}"

@tool
def git_checkout(branch_name: str, create: bool = False, cwd: str = ".") -> str:
    """Switch branch or create a new branch if create=True."""
    logger.log_tool_call("git_checkout", {"branch_name": branch_name, "create": create, "cwd": cwd})
    args = ["checkout", "-b", branch_name] if create else ["checkout", branch_name]
    code, output = _run_git(args, cwd=cwd)
    return output if code == 0 else f"Git Checkout Error: {output}"

@tool
def git_restore(file_path: str, cwd: str = ".") -> str:
    """Restore/discard uncommitted changes in a specific file."""
    logger.log_tool_call("git_restore", {"file_path": file_path, "cwd": cwd})
    code, output = _run_git(["restore", file_path], cwd=cwd)
    return f"Restored {file_path}" if code == 0 else f"Git Restore Error: {output}"
