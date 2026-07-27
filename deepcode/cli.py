"""
CLI Interface for DeepCode AI using Typer and Rich formatting.
"""

import sys
import typer
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from deepcode.graph.builder import create_deep_agent
from deepcode.config import get_settings

app = typer.Typer(
    name="deepcode",
    help="DeepCode AI - Production-grade autonomous AI Coding Assistant powered by LangGraph Deep Agents.",
    add_completion=False
)
console = Console()

@app.command()
def run(
    prompt: str = typer.Argument(..., help="Task prompt or GitHub issue description for DeepCode AI."),
    auto_approve: bool = typer.Option(False, "--auto-approve", "-y", help="Bypass safe approval gates.")
):
    """Run an autonomous AI engineering task on the repository."""
    console.print(Panel.fit("[bold blue]DeepCode AI[/bold blue] - Autonomous Coding Assistant", border_style="blue"))
    console.print(f"[bold green]Target Task:[/bold green] {prompt}\n")

    if auto_approve:
        get_settings().auto_approve_safe_actions = True

    agent = create_deep_agent()
    with console.status("[bold yellow]Executing Deep Agent Workflow...[/bold yellow]", spinner="dots"):
        result = agent.invoke({"user_request": prompt})

    console.print("\n[bold green][SUCCESS] Execution Completed![/bold green]\n")
    console.print(Panel(Markdown(result.get("final_summary", "Task executed successfully.")), title="Task Summary", border_style="green"))

@app.command()
def analyze(
    path: str = typer.Option(".", "--path", "-p", help="Target repository directory path.")
):
    """Scan and analyze repository architecture, dependencies, and security risks."""
    console.print(f"[bold cyan]Scanning repository at:[/bold cyan] {path}...")
    agent = create_deep_agent()
    result = agent.invoke({"user_request": f"Analyze repository architecture and security vulnerabilities at path '{path}'"})
    console.print(Markdown(result.get("final_summary", "Analysis completed.")))

@app.command()
def serve(
    host: str = typer.Option("127.0.0.1", "--host", "-h", help="Host interface."),
    port: int = typer.Option(8000, "--port", "-p", help="Server port.")
):
    """Start local LangGraph dev / server API for DeepCode AI."""
    console.print(f"[bold green]Starting DeepCode AI server on http://{host}:{port}...[/bold green]")
    import uvicorn
    from fastapi import FastAPI
    api_app = FastAPI(title="DeepCode AI Server")

    @api_app.get("/health")
    def health():
        return {"status": "ok", "service": "deepcode-ai"}

    @api_app.post("/task")
    def create_task(payload: dict):
        agent = create_deep_agent()
        return agent.invoke(payload)

    uvicorn.run(api_app, host=host, port=port)

if __name__ == "__main__":
    app()
