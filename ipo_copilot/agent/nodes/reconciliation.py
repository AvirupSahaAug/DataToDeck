"""
Cross-Document Reconciliation Node for DataToDeck
Compares metrics between spreadsheets (.xlsx) and regulatory PDF filings (.pdf),
scoped by entity/company, normalizes scaling units, detects variances, and audits discrepancies.
"""

import sqlite3
from typing import Dict, Any, List, Tuple
from ipo_copilot.agent.state import AgentState
from ipo_copilot.ingestion.pipeline import DB_PATH
from ipo_copilot.ingestion.schema import ReconciliationItem


def normalize_to_base_unit(val1: float, val2: float) -> Tuple[float, float]:
    """Normalizes scale differences (e.g. 45.0 in millions vs 45,000,000)."""
    if val1 == 0 or val2 == 0:
        return val1, val2

    ratio = val2 / val1
    if 900_000 <= ratio <= 1_100_000:
        return val1 * 1_000_000.0, val2
    elif 900_000 <= (1.0 / ratio) <= 1_100_000:
        return val1, val2 * 1_000_000.0
    elif 900 <= ratio <= 1_100:
        return val1 * 1_000.0, val2
    elif 900 <= (1.0 / ratio) <= 1_100:
        return val1, val2 * 1_000.0

    return val1, val2


def cross_document_reconciliation(entity_filter: str = None, tolerance_pct: float = 0.5) -> List[ReconciliationItem]:
    """
    Scans financial_metrics table to find pairs of spreadsheet vs PDF metrics and checks for variances.
    Scoped by company entity to prevent cross-company metric collisions.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    if entity_filter:
        cursor.execute("""
            SELECT entity, metric_name, fiscal_period, metric_value, formatted_value, source_doc, location_ref
            FROM financial_metrics
            WHERE (source_doc LIKE '%.xlsx' OR source_doc LIKE '%.xls') AND entity LIKE ?
        """, (f"%{entity_filter}%",))
        sheet_rows = cursor.fetchall()

        cursor.execute("""
            SELECT entity, metric_name, fiscal_period, metric_value, formatted_value, source_doc, location_ref
            FROM financial_metrics
            WHERE source_doc LIKE '%.pdf' AND entity LIKE ?
        """, (f"%{entity_filter}%",))
        pdf_rows = cursor.fetchall()
    else:
        cursor.execute("""
            SELECT entity, metric_name, fiscal_period, metric_value, formatted_value, source_doc, location_ref
            FROM financial_metrics
            WHERE source_doc LIKE '%.xlsx' OR source_doc LIKE '%.xls'
        """)
        sheet_rows = cursor.fetchall()

        cursor.execute("""
            SELECT entity, metric_name, fiscal_period, metric_value, formatted_value, source_doc, location_ref
            FROM financial_metrics
            WHERE source_doc LIKE '%.pdf'
        """)
        pdf_rows = cursor.fetchall()

    conn.close()

    # Index PDF metrics by (entity_lower, metric_lower, period_lower)
    pdf_dict = {}
    for r in pdf_rows:
        key = (r["entity"].strip().lower(), r["metric_name"].strip().lower(), r["fiscal_period"].strip().lower())
        pdf_dict[key] = r

    reconciliation_results: List[ReconciliationItem] = []
    seen_pairs = set()

    for s in sheet_rows:
        s_key = (s["entity"].strip().lower(), s["metric_name"].strip().lower(), s["fiscal_period"].strip().lower())
        if s_key in seen_pairs:
            continue

        if s_key in pdf_dict:
            seen_pairs.add(s_key)
            p = pdf_dict[s_key]

            s_val = s["metric_value"]
            p_val = p["metric_value"]

            norm_s_val, norm_p_val = normalize_to_base_unit(s_val, p_val)
            variance_amount = abs(norm_s_val - norm_p_val)
            variance_pct = (variance_amount / abs(norm_p_val) * 100) if norm_p_val != 0 else 0.0

            s_ref = f"{s['source_doc']} ({s['location_ref']})"
            p_ref = f"{p['source_doc']} ({p['location_ref']})"

            if variance_pct <= tolerance_pct:
                status = "MATCH"
                notes = f"Figures reconcile perfectly across {s['entity']} Model and Regulatory Filing."
            else:
                status = "DISCREPANCY"
                notes = f"CRITICAL VARIANCE for {s['entity']}: Model has ${norm_s_val/1e6:.1f}M vs Filing has ${norm_p_val/1e6:.1f}M ({variance_pct:.1f}% variance)."

            reconciliation_results.append(ReconciliationItem(
                metric_name=f"{s['metric_name']} ({s['entity']})",
                fiscal_period=s["fiscal_period"],
                spreadsheet_value=norm_s_val,
                spreadsheet_ref=s_ref,
                pdf_filing_value=norm_p_val,
                pdf_filing_ref=p_ref,
                variance_amount=variance_amount,
                variance_pct=round(variance_pct, 2),
                status=status,
                notes=notes
            ))

    return reconciliation_results


def reconciliation_node(state: AgentState) -> Dict[str, Any]:
    """Runs cross-document audit and formats structured reconciliation table."""
    entity_filter = state.get("entity_name")
    items = cross_document_reconciliation(entity_filter=entity_filter)
    citations = []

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
        "| Metric | Period | Spreadsheet Model | Regulatory Filing | Variance | Status |",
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
        "reconciliation_findings": [it.model_dump() for it in items],
        "citations": list(set(citations)),
        "draft_answer": answer,
        "confidence_score": 0.95
    }
