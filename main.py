"""
DataToDeck: Autonomous Quantitative Data Analyst & Presentation Engine
CLI Runner and Pipeline Orchestrator.
"""

import os
import sys
import argparse
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.markdown import Markdown
from rich.progress import Progress, SpinnerColumn, TextColumn

from agent.graph import build_graph
from agent.state import AgentState

load_dotenv()
console = Console()


def print_banner():
    banner = """
  ╔═══════════════════════════════════════════════════════════════════════╗
  ║   📊  DataToDeck : Autonomous Quantitative Analyst & PPTX Deck   ║
  ║   Powered by Model Context Protocol (MCP) • LangGraph • Gemini LLM    ║
  ╚═══════════════════════════════════════════════════════════════════════╝
    """
    console.print(f"[bold cyan]{banner}[/bold cyan]")


def run_pipeline(dataset_path: str, user_query: str, model_name: str = "gemini-2.0-flash-lite"):
    """Runs the full multi-agent LangGraph workflow."""
    print_banner()

    console.print(f"[bold green]▶ Target Dataset:[/bold green] {dataset_path}")
    console.print(f"[bold green]▶ Analytical Query:[/bold green] {user_query}")
    console.print(f"[bold green]▶ Configured Model:[/bold green] {os.getenv('GEMINI_MODEL', model_name)}\n")

    if not os.path.exists(dataset_path):
        console.print(f"[bold red]❌ Error:[/bold red] Dataset file '{dataset_path}' does not exist.")
        return

    # Check for GEMINI_API_KEY
    if not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
        console.print("[bold yellow]⚠️ Notice:[/bold yellow] No GEMINI_API_KEY detected. Agent will run in simulated mode with fallback algorithms.")

    initial_state: AgentState = {
        "user_query": user_query,
        "dataset_path": dataset_path,
        "messages": [],
        "schema_info": None,
        "analysis_plan": None,
        "sql_queries": [],
        "summary_metrics": {},
        "generated_charts": [],
        "deck_spec": None,
        "final_pptx_path": None,
        "executive_summary": None,
        "critique_feedback": None,
        "iteration_count": 0,
        "is_approved": False,
        "error_logs": []
    }

    graph = build_graph()

    console.print("[bold cyan]🚀 Starting LangGraph Multi-Agent Execution Pipeline...[/bold cyan]\n")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        task = progress.add_task("[yellow]Executing Agent Graph Nodes...", total=None)
        
        final_state = graph.invoke(initial_state)
        progress.update(task, completed=True, description="[green]Pipeline execution complete!")

    # Display Execution Results
    console.print("\n" + "="*70)
    console.print(Panel("[bold green]✅ Agent Workflow Completed Successfully![/bold green]", border_style="green"))

    # 1. Summary Metrics Table
    if final_state.get("summary_metrics"):
        table = Table(title="📊 Computed Business Metrics Snapshot", border_style="cyan")
        table.add_column("Metric", style="bold yellow")
        table.add_column("Value", style="bold white")
        for k, v in final_state["summary_metrics"].items():
            table.add_row(str(k).replace("_", " ").title(), str(v))
        console.print(table)

    # 2. Executed SQL Queries
    if final_state.get("sql_queries"):
        console.print("\n[bold cyan]🔍 Executed DuckDB SQL Queries via MCP:[/bold cyan]")
        for q in final_state["sql_queries"]:
            console.print(f" • [bold yellow]{q.get('name')}:[/bold yellow] `{q.get('query')}`")

    # 3. Generated Visualizations
    if final_state.get("generated_charts"):
        console.print("\n[bold cyan]📈 Generated Publication-Grade Charts:[/bold cyan]")
        for c in final_state["generated_charts"]:
            console.print(f" • [bold green]{c.get('summary')}:[/bold green] {c.get('path')}")

    # 4. Final PPTX Deck Location
    pptx_path = final_state.get("final_pptx_path")
    if pptx_path and os.path.exists(pptx_path):
        size_kb = os.path.getsize(pptx_path) / 1024.0
        console.print(f"\n[bold magenta]🎉 Executive PowerPoint Presentation (.pptx):[/bold magenta]")
        console.print(f" 📂 [bold underline]{os.path.abspath(pptx_path)}[/bold underline] ({size_kb:.1f} KB)\n")

    # 5. Critique Feedback
    if final_state.get("critique_feedback"):
        console.print(f"[bold blue]📋 Critic Evaluation:[/bold blue] {final_state.get('critique_feedback')}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="DataToDeck: Autonomous Data Analyst & Presentation Engine")
    parser.add_argument("--dataset", type=str, default="data/saas_metrics.csv", help="Path to CSV/Parquet dataset")
    parser.add_argument("--query", type=str, default="Analyze customer churn patterns by plan tier and support tickets, and build an executive review deck.", help="Analytical query")
    parser.add_argument("--model", type=str, default="gemini-2.0-flash-lite", help="Gemini model identifier (default: gemini-2.0-flash-lite)")

    args = parser.parse_args()
    run_pipeline(args.dataset, args.query, args.model)
