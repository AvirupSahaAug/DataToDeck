"""
DataToDeck — Agentic Document Intelligence & Reconciliation Engine
CLI Entrypoint for Ingestion, Querying, Reconciliation Audits, Evaluation, and Server Launch.
"""

import os
import sys
import argparse
import json
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.markdown import Markdown

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ipo_copilot.ingestion.pipeline import ingest_document_file, DB_PATH
from ipo_copilot.rag.vector_store import get_vector_store
from ipo_copilot.agent.graph import build_ipo_agent_graph
from ipo_copilot.agent.state import AgentState
from ipo_copilot.agent.nodes.reconciliation import cross_document_reconciliation
from ipo_copilot.eval.benchmark import run_benchmark_evaluation

console = Console()


def print_banner():
    banner = """
  ╔═══════════════════════════════════════════════════════════════════════╗
  ║    📊  DataToDeck : Agentic Financial Document Intelligence & Audit    ║
  ║    Powered by LangGraph • Local RAG • NL-to-SQL • FastMCP • Guardrails  ║
  ╚═══════════════════════════════════════════════════════════════════════╝
    """
    console.print(f"[bold cyan]{banner}[/bold cyan]")


def cmd_ingest(files, entity_name="Acme Corp"):
    """Ingests spreadsheets and PDFs into SQLite and Vector Store."""
    print_banner()
    vs = get_vector_store()
    
    console.print(f"[bold green]▶ Ingesting {len(files)} document(s) for entity:[/bold green] [bold yellow]{entity_name}[/bold yellow]\n")
    
    for f in files:
        if not os.path.exists(f):
            console.print(f"[bold red]❌ File not found:[/bold red] {f}")
            continue
        res = ingest_document_file(f, entity_name=entity_name, vector_store=vs)
        console.print(f" • [bold white]{res['filename']}[/bold white] ({res['file_type']}): "
                      f"[cyan]{res['metrics_saved_db']} metrics saved to DB[/cyan] | "
                      f"[magenta]{res['chunks_indexed']} vector chunks indexed[/magenta]")
    console.print("\n[bold green]✅ Ingestion completed successfully![/bold green]\n")


def cmd_query(query_text, entity_name="Acme Corp"):
    """Submits analyst query to LangGraph agent with citations and review flags."""
    print_banner()
    graph = build_ipo_agent_graph()

    console.print(f"[bold green]▶ Analyst Query:[/bold green] {query_text}")
    console.print(f"[bold green]▶ Target Entity:[/bold green] {entity_name}\n")

    initial_state: AgentState = {
        "query": query_text,
        "entity_name": entity_name,
        "messages": [],
        "intent": None,
        "retrieved_chunks": [],
        "sql_query": None,
        "sql_result": None,
        "spreadsheet_data": None,
        "live_market_data": None,
        "reconciliation_findings": None,
        "draft_answer": None,
        "citations": [],
        "confidence_score": 0.8,
        "flagged_for_human_review": False,
        "flag_reasons": [],
        "eval_checks": {},
        "final_response": None,
        "error_logs": []
    }

    final_state = graph.invoke(initial_state)
    resp = final_state.get("final_response", {})

    console.print(Panel(f"[bold cyan]Router Intent Dispatched:[/bold cyan] [bold yellow]{resp.get('intent')}[/bold yellow] | "
                        f"[bold cyan]Confidence:[/bold cyan] [bold white]{resp.get('confidence_score')*100:.0f}%[/bold white] | "
                        f"[bold cyan]Review Flag:[/bold cyan] {'[bold red]FLAGGED FOR HUMAN REVIEW[/bold red]' if resp.get('flagged_for_human_review') else '[bold green]AUTO-DELIVERED[/bold green]'}",
                        border_style="cyan"))

    console.print("\n[bold cyan]📝 Analyst Intelligence Response:[/bold cyan]")
    console.print(Markdown(resp.get("answer", "")))

    if resp.get("citations"):
        console.print("\n[bold magenta]📚 Source Citations & Audit Traceability:[/bold magenta]")
        for c in resp["citations"]:
            cit_text = c if isinstance(c, str) else c.get("citation", str(c))
            console.print(f" • [dim white]{cit_text}[/dim white]")

    if resp.get("flagged_for_human_review"):
        console.print("\n[bold red]⚠️ Guardrail Review Flag Alert:[/bold red]")
        for r in resp.get("flag_reasons", []):
            console.print(f" • [red]{r}[/red]")
    console.print()


def cmd_reconcile():
    """Runs cross-document reconciliation between spreadsheet models and PDF filings."""
    print_banner()
    items = cross_document_reconciliation()

    matches = [i for i in items if i.status == "MATCH"]
    discrepancies = [i for i in items if i.status == "DISCREPANCY"]

    console.print(f"[bold cyan]🔍 Cross-Document Reconciliation Audit Summary:[/bold cyan]")
    console.print(f" • [bold white]Total Overlapping Line Items:[/bold white] {len(items)}")
    console.print(f" • [bold green]Reconciled Clean Matches:[/bold green] {len(matches)}")
    console.print(f" • [bold red]Flagged Audit Discrepancies:[/bold red] {len(discrepancies)}\n")

    table = Table(title="📊 Cross-Document Reconciliation Audit Matrix", border_style="cyan")
    table.add_column("Metric Name", style="bold white")
    table.add_column("Period", style="cyan")
    table.add_column("Spreadsheet (.xlsx)", style="yellow")
    table.add_column("Regulatory Filing (.pdf)", style="magenta")
    table.add_column("Variance", style="bold white")
    table.add_column("Audit Status", style="bold")

    for it in items:
        status_style = "[bold green]✅ MATCH[/bold green]" if it.status == "MATCH" else f"[bold red]🚨 DISCREPANCY ({it.variance_pct}%)[/bold red]"
        s_val = f"${it.spreadsheet_value/1e6:.1f}M" if it.spreadsheet_value and it.spreadsheet_value >= 1e6 else str(it.spreadsheet_value)
        p_val = f"${it.pdf_filing_value/1e6:.1f}M" if it.pdf_filing_value and it.pdf_filing_value >= 1e6 else str(it.pdf_filing_value)
        table.add_row(it.metric_name, it.fiscal_period, s_val, p_val, f"{it.variance_pct}%", status_style)

    console.print(table)
    console.print()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="DataToDeck — Agentic Financial Document Intelligence & Reconciliation Engine")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Ingest
    p_ingest = subparsers.add_parser("ingest", help="Ingest spreadsheet and PDF documents")
    p_ingest.add_argument("files", nargs="+", help="File paths to .xlsx and .pdf documents")
    p_ingest.add_argument("--entity", type=str, default="Acme Corp", help="Entity / Company name")

    # Query
    p_query = subparsers.add_parser("query", help="Query the DataToDeck agent")
    p_query.add_argument("query", type=str, help="Question to ask")
    p_query.add_argument("--entity", type=str, default="Acme Corp", help="Entity / Company name")

    # Reconcile
    subparsers.add_parser("reconcile", help="Run cross-document reconciliation audit")

    # Eval
    subparsers.add_parser("eval", help="Run benchmark evaluation suite")

    # Server
    subparsers.add_parser("server", help="Start FastAPI REST API server")

    args = parser.parse_args()

    if args.command == "ingest":
        cmd_ingest(args.files, entity_name=args.entity)
    elif args.command == "query":
        cmd_query(args.query, entity_name=args.entity)
    elif args.command == "reconcile":
        cmd_reconcile()
    elif args.command == "eval":
        from ipo_copilot.eval.benchmark import run_benchmark_evaluation
        report = run_benchmark_evaluation()
        print(json.dumps(report["benchmark_summary"], indent=2))
    elif args.command == "server":
        import uvicorn
        uvicorn.run("ipo_copilot.api.app:app", host="0.0.0.0", port=8000)
    else:
        cmd_query("What are the customer concentration risks and pending litigations in the DRHP?")
