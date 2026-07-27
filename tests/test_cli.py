"""
Unit tests for Typer CLI commands.
"""

from typer.testing import CliRunner
from deepcode.cli import app

runner = CliRunner()

def test_cli_analyze_command():
    result = runner.invoke(app, ["analyze", "--path", "."])
    assert result.exit_code == 0
    assert "Scanning repository" in result.output

def test_cli_run_command():
    result = runner.invoke(app, ["run", "Analyze repository structure", "--auto-approve"])
    assert result.exit_code == 0
    assert "DeepCode AI" in result.output
