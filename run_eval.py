"""
Evaluation Benchmark CLI for IPO Copilot
Runs automated quality rubrics, faithfulness, routing, citation, and guardrail metrics.
"""

import os
import sys
import json
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ipo_copilot.eval.benchmark import run_benchmark_evaluation

console = Console()

if __name__ == "__main__":
    console.print("\n[bold cyan]🔍 Executing IPO Copilot Automated Benchmark Suite...[/bold cyan]\n")
    report = run_benchmark_evaluation()

    summary = report.get("benchmark_summary", {})
    
    table = Table(title="🏆 IPO Copilot Benchmark Results", border_style="green")
    table.add_column("Metric", style="bold yellow")
    table.add_column("Score", style="bold white")

    table.add_row("Total Test Cases", str(summary.get("total_questions", 0)))
    table.add_row("Overall Passed", f"{summary.get('overall_passed', 0)} / {summary.get('total_questions', 0)}")
    table.add_row("Overall Pass Rate", f"{summary.get('overall_pass_rate_pct', 0)}%")
    table.add_row("Routing Accuracy", f"{summary.get('routing_accuracy_pct', 0)}%")
    table.add_row("Citation Traceability Rate", f"{summary.get('citation_accuracy_pct', 0)}%")
    table.add_row("Guardrail Review Flagging Rate", f"{summary.get('guardrail_accuracy_pct', 0)}%")
    table.add_row("Evaluation Duration", f"{summary.get('evaluation_duration_seconds', 0)}s")

    console.print(table)

    console.print("\n[bold cyan]📋 Individual Question Results:[/bold cyan]")
    for r in report.get("test_results", []):
        status = "[green]PASSED[/green]" if r.get("test_passed") else "[red]FAILED[/red]"
        flag_badge = "[yellow][FLAGGED FOR REVIEW][/yellow]" if r.get("flagged_for_human_review") else "[blue][AUTO-DELIVERED][/blue]"
        console.print(f" • [bold]{r.get('id')}[/bold] ({r.get('category')}): {status} {flag_badge}")
        console.print(f"   [dim]Query:[/dim] {r.get('question')}")
        console.print(f"   [dim]Intent:[/dim] {r.get('actual_intent')} | [dim]Preview:[/dim] {r.get('answer_preview')}\n")
