"""
Reconciliation Node for DataToDeck
Compares financial metrics extracted from spreadsheets (via DuckDB/pandas)
and regulatory PDF filings (via PyMuPDF/RAG), producing a structured list of:
{metric, spreadsheet_value, pdf_value, match: bool, source_refs}.
"""

from typing import Dict, Any, List
from agent.state import AgentState
from ipo_copilot.agent.nodes.reconciliation import cross_document_reconciliation


def reconciliation_node(state: AgentState) -> Dict[str, Any]:
    """Runs cross-document audit and formats structured reconciliation table."""
    items = cross_document_reconciliation()
    citations = []

    structured_reconciled = []
    for it in items:
        structured_reconciled.append({
            "metric": it.metric_name,
            "period": it.fiscal_period,
            "spreadsheet_value": it.spreadsheet_value,
            "pdf_value": it.pdf_filing_value,
            "match": (it.status == "MATCH"),
            "variance_pct": it.variance_pct,
            "status": it.status,
            "source_refs": {
                "spreadsheet_ref": it.spreadsheet_ref,
                "pdf_filing_ref": it.pdf_filing_ref
            },
            "notes": it.notes
        })

    if not items:
        return {
            "reconciliation_findings": [],
            "citations": [],
            "draft_answer": "No overlapping metrics found between spreadsheets and PDF filings to reconcile.",
            "confidence_score": 0.5
        }

    discrepancies = [it for it in items if it.status == "DISCREPANCY"]
    matches = [it for it in items if it.status == "MATCH"]

    lines = [
        "## 🔍 Cross-Document Financial Reconciliation Audit Report",
        f"**Audit Summary:** Scanned **{len(items)}** financial line items across Spreadsheet Models vs Regulatory PDF Filings.",
        f"- **Reconciled Clean Matches:** {len(matches)}",
        f"- **Flagged Discrepancies:** {len(discrepancies)}",
        "\n### 📊 Detailed Line-by-Line Audit Table:",
        "| Metric | Period | Spreadsheet Model | Regulatory PDF Filing | Variance | Status |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |"
    ]

    for it in items:
        status_badge = "✅ MATCH" if it.status == "MATCH" else f"🚨 **DISCREPANCY ({it.variance_pct}%)**"
        s_val = f"${it.spreadsheet_value/1e6:.1f}M" if it.spreadsheet_value and it.spreadsheet_value >= 1e6 else str(it.spreadsheet_value)
        p_val = f"${it.pdf_filing_value/1e6:.1f}M" if it.pdf_filing_value and it.pdf_filing_value >= 1e6 else str(it.pdf_filing_value)
        lines.append(f"| **{it.metric_name}** | {it.fiscal_period} | {s_val} | {p_val} | {it.variance_pct}% | {status_badge} |")
        
        if it.spreadsheet_ref:
            citations.append(f"[{it.spreadsheet_ref}]")
        if it.pdf_filing_ref:
            citations.append(f"[{it.pdf_filing_ref}]")

    if discrepancies:
        lines.append("\n### ⚠️ Critical Discrepancy Alerts:")
        for d in discrepancies:
            lines.append(f"- 🚨 **{d.metric_name} ({d.fiscal_period})**: {d.notes}")

    answer = "\n".join(lines)
    return {
        "reconciliation_findings": structured_reconciled,
        "citations": list(set(citations)),
        "draft_answer": answer,
        "confidence_score": 0.95
    }
