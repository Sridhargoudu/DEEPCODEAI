"""
Model Context Protocol (MCP) Client Engine for DeepCode Studio.
Manages persistent MCP server configurations and executes real JSON-RPC 2.0 tool calls
over HTTP/SSE endpoints or local stdio subprocesses.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx


class MCPServerClient:
    """Persistent MCP registry and JSON-RPC 2.0 client (stdio & HTTP transports)."""

    def __init__(self, config_path: Optional[str] = None):
        default_path = Path(".deepcode") / "config" / "mcp_servers.json"
        self.config_path = Path(config_path or os.getenv("MCP_CONFIG_PATH") or default_path)
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self.registered_servers: Dict[str, Dict[str, Any]] = {}
        self._load_or_seed()

    def _default_templates(self) -> Dict[str, Dict[str, Any]]:
        """Honest unconfigured templates users can activate with a command or URL."""
        return {
            "github": {
                "name": "GitHub MCP",
                "transport": "stdio",
                "command": "npx",
                "args": ["-y", "@modelcontextprotocol/server-github"],
                "url": "",
                "status": "unconfigured",
                "tools": ["list_prs", "get_issue", "create_comment"],
                "description": "Connect GitHub issues, PRs, and repositories (requires GITHUB_TOKEN).",
            },
            "filesystem": {
                "name": "Filesystem MCP",
                "transport": "stdio",
                "command": "npx",
                "args": ["-y", "@modelcontextprotocol/server-filesystem", "."],
                "url": "",
                "status": "unconfigured",
                "tools": ["read_file", "list_directory", "search_files"],
                "description": "Local filesystem access over MCP stdio.",
            },
            "postgres": {
                "name": "Postgres MCP",
                "transport": "stdio",
                "command": "npx",
                "args": ["-y", "@modelcontextprotocol/server-postgres"],
                "url": "",
                "status": "unconfigured",
                "tools": ["query", "list_tables", "describe_schema"],
                "description": "Read/query PostgreSQL databases over MCP.",
            },
        }

    def _load_or_seed(self) -> None:
        if self.config_path.exists():
            try:
                data = json.loads(self.config_path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    self.registered_servers = data
                    return
            except Exception:
                pass
        self.registered_servers = self._default_templates()
        self._save()

    def _save(self) -> None:
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self.config_path.write_text(json.dumps(self.registered_servers, indent=2), encoding="utf-8")

    def list_servers(self) -> List[Dict[str, Any]]:
        """Return registered MCP servers and their live configuration status."""
        return [{"server_id": k, **v} for k, v in self.registered_servers.items()]

    def register_server(
        self,
        server_id: str,
        name: Optional[str] = None,
        transport: str = "http",
        url: str = "",
        command: str = "",
        args: Optional[List[str]] = None,
        env: Optional[Dict[str, str]] = None,
        tools: Optional[List[str]] = None,
        description: str = "",
    ) -> Dict[str, Any]:
        """Register or update an MCP server configuration persistently."""
        sid = server_id.strip().lower().replace(" ", "-")
        if not sid:
            raise ValueError("server_id is required.")
        transport_norm = transport.lower().strip()
        if transport_norm not in ("http", "sse", "stdio"):
            raise ValueError("transport must be 'http', 'sse', or 'stdio'.")

        configured = bool(url.strip()) if transport_norm in ("http", "sse") else bool(command.strip())
        entry: Dict[str, Any] = {
            "name": name or sid,
            "transport": transport_norm,
            "url": url.strip(),
            "command": command.strip(),
            "args": args or [],
            "env": env or {},
            "tools": tools or [],
            "description": description,
            "status": "configured" if configured else "unconfigured",
        }
        self.registered_servers[sid] = entry
        self._save()
        return {"server_id": sid, **entry}

    def remove_server(self, server_id: str) -> bool:
        """Delete a registered MCP server configuration."""
        if server_id in self.registered_servers:
            del self.registered_servers[server_id]
            self._save()
            return True
        return False

    def _rpc_http(self, url: str, method: str, params: Dict[str, Any], timeout: int = 30) -> Dict[str, Any]:
        payload = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        with httpx.Client(timeout=timeout) as client:
            resp = client.post(url, json=payload, headers={"Content-Type": "application/json"})
            resp.raise_for_status()
            return resp.json()

    def _rpc_stdio(
        self,
        command: str,
        args: List[str],
        env: Optional[Dict[str, str]],
        method: str,
        params: Dict[str, Any],
        timeout: int = 30,
    ) -> Dict[str, Any]:
        proc_env = {**os.environ, **(env or {})}
        init_msg = json.dumps({
            "jsonrpc": "2.0",
            "id": 0,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "deepcode-ai", "version": "1.0.0"},
            },
        })
        req_msg = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
        stdin_data = f"{init_msg}\n{req_msg}\n"

        proc = subprocess.run(
            [command, *args],
            input=stdin_data,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=proc_env,
            check=False,
        )
        # Parse the last valid JSON-RPC line with id == 1
        last_json: Optional[Dict[str, Any]] = None
        for line in proc.stdout.splitlines():
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                parsed = json.loads(line)
                if parsed.get("id") == 1:
                    return parsed
                last_json = parsed
            except json.JSONDecodeError:
                continue
        if last_json is not None:
            return last_json
        raise RuntimeError(proc.stderr.strip() or f"No JSON-RPC response from '{command}' (exit {proc.returncode}).")

    def list_tools(self, server_id: str) -> Dict[str, Any]:
        """Discover live tools from a configured MCP server via JSON-RPC tools/list."""
        if server_id not in self.registered_servers:
            return {"status": "ERROR", "message": f"MCP server '{server_id}' not found."}
        srv = self.registered_servers[server_id]
        if srv.get("status") == "unconfigured":
            return {"status": "ERROR", "message": f"MCP server '{server_id}' is unconfigured. Set a URL or command first."}

        try:
            if srv["transport"] in ("http", "sse"):
                rpc_res = self._rpc_http(srv["url"], "tools/list", {})
            else:
                rpc_res = self._rpc_stdio(srv["command"], srv.get("args", []), srv.get("env"), "tools/list", {})

            if "error" in rpc_res:
                return {"status": "ERROR", "server_id": server_id, "error": rpc_res["error"]}

            tools = rpc_res.get("result", {}).get("tools", [])
            srv["tools"] = [t.get("name", "") for t in tools if isinstance(t, dict) and t.get("name")]
            srv["status"] = "active"
            self._save()
            return {"status": "SUCCESS", "server_id": server_id, "tools": tools}
        except Exception as exc:
            srv["status"] = "error"
            srv["last_error"] = str(exc)
            self._save()
            return {"status": "ERROR", "server_id": server_id, "message": str(exc)}

    def execute_tool(self, server_id: str, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a real JSON-RPC 2.0 tools/call request on the target MCP server."""
        if server_id not in self.registered_servers:
            return {"status": "ERROR", "message": f"MCP server '{server_id}' not found."}

        srv = self.registered_servers[server_id]
        if srv.get("status") == "unconfigured":
            return {
                "status": "ERROR",
                "message": f"MCP server '{server_id}' is unconfigured. Register a valid URL or command first.",
            }

        try:
            params = {"name": tool_name, "arguments": arguments}
            if srv["transport"] in ("http", "sse"):
                rpc_res = self._rpc_http(srv["url"], "tools/call", params)
            else:
                rpc_res = self._rpc_stdio(srv["command"], srv.get("args", []), srv.get("env"), "tools/call", params)

            if "error" in rpc_res:
                return {"status": "ERROR", "server_id": server_id, "tool": tool_name, "error": rpc_res["error"]}

            srv["status"] = "active"
            srv.pop("last_error", None)
            self._save()
            return {
                "status": "SUCCESS",
                "server_id": server_id,
                "tool": tool_name,
                "result": rpc_res.get("result"),
            }
        except Exception as exc:
            srv["status"] = "error"
            srv["last_error"] = str(exc)
            self._save()
            return {"status": "ERROR", "server_id": server_id, "tool": tool_name, "message": str(exc)}
