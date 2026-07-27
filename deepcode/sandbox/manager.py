"""
Docker Sandbox & Local Shell Execution Engine for DeepCode Studio.
Provides isolated container execution environments or real-time local shell execution across Windows PowerShell/cmd and Unix bash.
"""

import os
import sys
import subprocess
import shutil
from typing import Dict, Any, Optional

class DockerSandboxManager:
    """Manages containerized Docker execution and interactive local shell sessions."""

    def __init__(self, workspace_path: Optional[str] = None, image: str = "python:3.12-slim"):
        self.workspace_path = os.path.abspath(workspace_path or os.getcwd())
        self.image = image
        self.container_name_prefix = "deepcode_sandbox"
        self.current_working_dir = self.workspace_path

    def set_workspace_path(self, path: str):
        """Update target local workspace directory."""
        if os.path.exists(path) and os.path.isdir(path):
            self.workspace_path = os.path.abspath(path)
            self.current_working_dir = self.workspace_path

    def _check_docker_available(self) -> bool:
        """Check if Docker CLI daemon is active and running on host system."""
        docker_bin = shutil.which("docker")
        if not docker_bin:
            return False
        try:
            res = subprocess.run(
                ["docker", "info"],
                capture_output=True,
                text=True,
                timeout=3,
                check=False
            )
            return res.returncode == 0
        except Exception:
            return False

    def execute_command(
        self,
        command: str,
        timeout: int = 300,
        env_vars: Optional[Dict[str, str]] = None,
        cwd: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Execute command inside Docker container or local shell mounted to workspace root.
        Tracks working directory across `cd` calls and handles builtins like `cls` / `clear`.
        """
        target_cwd = os.path.abspath(cwd or self.current_working_dir)
        stripped_cmd = command.strip()

        # Handle 'cls' or 'clear'
        if stripped_cmd in ["cls", "clear"]:
            return {
                "exit_code": 0,
                "stdout": "\x1bc",  # ANSI clear screen
                "stderr": "",
                "cwd": target_cwd,
                "sandbox": "builtin"
            }

        # Handle 'cd' command directly
        if stripped_cmd.startswith("cd ") or stripped_cmd == "cd":
            if stripped_cmd == "cd":
                new_path = self.workspace_path
            else:
                target_dir = stripped_cmd[3:].strip().strip('"').strip("'")
                new_path = os.path.abspath(os.path.join(target_cwd, target_dir))

            if os.path.exists(new_path) and os.path.isdir(new_path):
                self.current_working_dir = new_path
                return {
                    "exit_code": 0,
                    "stdout": f"Changed directory to '{new_path}'",
                    "stderr": "",
                    "cwd": new_path,
                    "sandbox": "builtin"
                }
            else:
                return {
                    "exit_code": 1,
                    "stdout": "",
                    "stderr": f"cd: directory not found: '{stripped_cmd[3:].strip()}'",
                    "cwd": target_cwd,
                    "sandbox": "builtin"
                }

        # Run inside Docker sandbox if active
        if self._check_docker_available():
            try:
                cmd = [
                    "docker", "run", "--rm",
                    "-v", f"{self.workspace_path}:/workspace",
                    "-w", "/workspace",
                    "--network", "host"
                ]
                if env_vars:
                    for k, v in env_vars.items():
                        cmd.extend(["-e", f"{k}={v}"])

                cmd.extend([self.image, "sh", "-c", command])

                res = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                    check=False
                )
                return {
                    "exit_code": res.returncode,
                    "stdout": res.stdout,
                    "stderr": res.stderr,
                    "cwd": target_cwd,
                    "sandbox": "docker"
                }
            except Exception as e:
                return {
                    "exit_code": -1,
                    "stdout": "",
                    "stderr": f"Docker sandbox execution error: {str(e)}",
                    "cwd": target_cwd,
                    "sandbox": "docker_failed"
                }

        # Interactive local shell execution (Powershell/cmd on Windows, sh/bash on Unix)
        try:
            exec_env = {**os.environ, **(env_vars or {})}
            
            # On Windows, execute via powershell or cmd to support all builtins (dir, echo, type, python, pytest, npm)
            if sys.platform == "win32":
                shell_cmd = ["powershell.exe", "-NoProfile", "-Command", command]
            else:
                shell_cmd = command

            res = subprocess.run(
                shell_cmd,
                shell=(sys.platform != "win32"),
                cwd=target_cwd,
                capture_output=True,
                text=True,
                timeout=timeout,
                env=exec_env
            )

            # Combine stdout and stderr if stderr contains useful info
            output_text = res.stdout
            if res.stderr and not output_text:
                output_text = res.stderr
            elif res.stderr:
                output_text = f"{res.stdout}\n{res.stderr}"

            return {
                "exit_code": res.returncode,
                "stdout": output_text,
                "stderr": res.stderr,
                "cwd": target_cwd,
                "sandbox": "local_shell"
            }
        except Exception as e:
            return {
                "exit_code": -1,
                "stdout": "",
                "stderr": f"Local shell execution error: {str(e)}",
                "cwd": target_cwd,
                "sandbox": "failed"
            }
