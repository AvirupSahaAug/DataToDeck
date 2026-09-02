"""
Evaluation Benchmark CLI for DataToDeck
Reports RAGAS metrics (Faithfulness, Relevancy, Precision) separately for Synthetic & Real-World Filings.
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
    console.print("\n[bold cyan]🔍 Executing DataToDeck Benchmark Evaluation Suite (Dual-Fixture)...[/bold cyan]\n")
    report = run_benchmark_evaluation()

    overall = report.get("overall_summary", {})
    synth = report.get("synthetic_fixture", {}).get("summary", {})
    real = report.get("real_filing_fixture", {}).get("summary", {})

    # Overall Table
    t_over = Table(title="🏆 Overall Benchmark Performance", border_style="green")
    t_over.add_column("Metric", style="bold yellow")
    t_over.add_column("Score", style="bold white")
    t_over.add_row("Total Questions Audited", str(overall.get("total_questions", 0)))
    t_over.add_row("Overall Passed", f"{overall.get('overall_passed', 0)} / {overall.get('total_questions', 0)}")
    t_over.add_row("Overall Pass Rate", f"{overall.get('overall_pass_rate_pct', 0)}%")
    t_over.add_row("Evaluation Duration", f"{overall.get('evaluation_duration_seconds', 0)}s")
    console.print(t_over)

    # Fixture Comparison Table
    t_comp = Table(title="📊 Fixture Breakdown: Synthetic vs Real-World SEC Filings", border_style="cyan")
    t_comp.add_column("Evaluation Dimension", style="bold white")
    t_comp.add_column("Synthetic Fixture (Acme Corp)", style="yellow")
    t_comp.add_column("Real Filing (Snowflake / Apple)", style="magenta")

    t_comp.add_row("Pass Rate", f"{synth.get('pass_rate_pct')}% ({synth.get('overall_passed')}/{synth.get('total_questions')})", f"{real.get('pass_rate_pct')}% ({real.get('overall_passed')}/{real.get('total_questions')})")
    t_comp.add_row("Routing Accuracy", f"{synth.get('routing_accuracy_pct')}%", f"{real.get('routing_accuracy_pct')}%")
    t_comp.add_row("Citation Traceability Rate", f"{synth.get('citation_accuracy_pct')}%", f"{real.get('citation_accuracy_pct')}%")
    t_comp.add_row("Guardrail Review Flagging", f"{synth.get('guardrail_accuracy_pct')}%", f"{real.get('guardrail_accuracy_pct')}%")
    t_comp.add_row("RAGAS Faithfulness", f"{synth.get('ragas_faithfulness'):.2f}", f"{real.get('ragas_faithfulness'):.2f}")
    t_comp.add_row("RAGAS Answer Relevancy", f"{synth.get('ragas_answer_relevancy'):.2f}", f"{real.get('ragas_answer_relevancy'):.2f}")
    t_comp.add_row("RAGAS Context Precision", f"{synth.get('ragas_context_precision'):.2f}", f"{real.get('ragas_context_precision'):.2f}")
    t_comp.add_row("Composite RAGAS Score", f"[bold green]{synth.get('composite_ragas_score'):.2f}[/bold green]", f"[bold green]{real.get('composite_ragas_score'):.2f}[/bold green]")
    
    console.print(t_comp)

    # Detailed Q&A
    console.print("\n[bold cyan]📋 Individual Question Results:[/bold cyan]")
    all_results = report.get("synthetic_fixture", {}).get("results", []) + report.get("real_filing_fixture", {}).get("results", [])
    for r in all_results:
        status = "[green]PASSED[/green]" if r.get("test_passed") else "[red]FAILED[/red]"
        flag_badge = "[yellow][FLAGGED FOR REVIEW][/yellow]" if r.get("flagged_for_human_review") else "[blue][AUTO-DELIVERED][/blue]"
        ragas = r.get("ragas_metrics", {})
        console.print(f" • [bold]{r.get('id')}[/bold] ({r.get('category')}): {status} {flag_badge} | [dim]RAGAS Score:[/dim] {ragas.get('ragas_score', 0)}")
        console.print(f"   [dim]Query:[/dim] {r.get('question')}")
        console.print(f"   [dim]Intent:[/dim] {r.get('actual_intent')} | [dim]Preview:[/dim] {r.get('answer_preview')}\n")
