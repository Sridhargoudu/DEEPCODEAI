"""
Unit tests for Docker Sandbox Manager & MCP Client engine.
"""

from deepcode.sandbox.manager import DockerSandboxManager
from deepcode.mcp.client import MCPServerClient

def test_docker_sandbox_execution():
    sandbox = DockerSandboxManager()
    res = sandbox.execute_command("echo 'Hello Sandbox'")
    assert res["exit_code"] == 0
    assert "Hello Sandbox" in res["stdout"]

def test_mcp_client_list():
    mcp = MCPServerClient()
    servers = mcp.list_servers()
    assert len(servers) >= 8
    server_ids = [s["server_id"] for s in servers]
    assert "github" in server_ids
    assert "postgres" in server_ids
    assert "kubernetes" in server_ids

def test_mcp_tool_execution():
    mcp = MCPServerClient()
    res = mcp.execute_tool("github", "list_prs", {"state": "open"})
    assert res["status"] == "SUCCESS"
    assert "github" in res["server_id"]
