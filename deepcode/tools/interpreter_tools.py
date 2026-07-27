"""
Python Interpreter Tool for DeepCode AI.
Executes Python code dynamically to compute exact mathematical, statistical, coverage, lines-of-code (LOC), and complexity metrics.
Never estimates metrics - executes code to calculate exact values.
"""

import sys
import io
import traceback
from langchain_core.tools import tool
from deepcode.logging.logger import logger

@tool
def python_interpreter(code: str) -> str:
    """
    Execute arbitrary Python code to compute exact coverage, statistics, lines of code (LOC), complexity metrics, or dependency counts.
    Returns stdout, stderr, and return value.
    """
    logger.log_tool_call("python_interpreter", {"code_snippet": code[:60] + "..."})
    
    stdout_buffer = io.StringIO()
    stderr_buffer = io.StringIO()
    
    old_stdout = sys.stdout
    old_stderr = sys.stderr
    
    local_scope = {}
    global_scope = {
        "__builtins__": __builtins__,
        "sys": sys,
        "io": io
    }

    try:
        sys.stdout = stdout_buffer
        sys.stderr = stderr_buffer
        
        exec(code, global_scope, local_scope)
        
        out = stdout_buffer.getvalue()
        err = stderr_buffer.getvalue()
        
        result_parts = []
        if out:
            result_parts.append(f"[Output]:\n{out.strip()}")
        if err:
            result_parts.append(f"[Stderr]:\n{err.strip()}")
        if local_scope:
            scope_repr = {k: str(v) for k, v in local_scope.items() if not k.startswith("__")}
            result_parts.append(f"[Scope State]: {scope_repr}")

        if not result_parts:
            return "Execution completed successfully with no stdout output."
        return "\n".join(result_parts)

    except Exception as ex:
        err_msg = traceback.format_exc()
        return f"Interpreter Execution Error:\n{err_msg}"
    finally:
        sys.stdout = old_stdout
        sys.stderr = old_stderr
