"""
Spreadsheet Reasoner Node for IPO Copilot
Executes multi-tab financial model calculations, Cap Table dilution models, and margin analysis with exact cell citations.
"""

import sqlite3
import json
from typing import Dict, Any, List
from ipo_copilot.agent.state import AgentState
from ipo_copilot.agent.llm import get_llm, extract_llm_text
from ipo_copilot.ingestion.pipeline import DB_PATH
from langchain_core.messages import SystemMessage, HumanMessage


def spreadsheet_reasoner_node(state: AgentState) -> Dict[str, Any]:
    """Queries spreadsheet records from SQLite and performs multi-tab financial reasoning."""
    query = state.get("query", "")
    
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Query all spreadsheet metrics
    cursor.execute("""
        SELECT statement_type, metric_name, raw_metric_label, fiscal_period, metric_value, formatted_value, unit, source_doc, location_ref
        FROM financial_metrics
        WHERE source_doc LIKE '%.xlsx' OR source_doc LIKE '%.xls'
        ORDER BY statement_type, fiscal_period
    """)
    rows = cursor.fetchall()
    conn.close()

    metrics_list = [dict(r) for r in rows]
    citations = [f"[{m['source_doc']} | {m['location_ref']}]" for m in metrics_list[:6]]

    if not metrics_list:
        return {
            "spreadsheet_data": {},
            "citations": [],
            "draft_answer": "No spreadsheet financial model metrics found in the database. Please ingest the financial model spreadsheet first.",
            "confidence_score": 0.2
        }

    # Format metrics context
    metrics_summary = json.dumps(metrics_list[:40], indent=2)

    llm = get_llm()
    prompt = f"""
You are a Principal Investment Banking & Private Equity Analyst.
Answer the following spreadsheet calculation question using the structured spreadsheet data below.

Instructions:
1. Show your step-by-step mathematical reasoning (e.g. Cap Table share count breakdown, ownership %, margins, growth rates).
2. For every input number used, explicitly cite its exact cell reference, e.g. [acme_model.xlsx | Sheet: Cap Table, Cell: C12].
3. Format percentages to 1 decimal place and currency clearly.

Spreadsheet Extracted Metrics:
{metrics_summary}

User Question: {query}
"""

    messages = [
        SystemMessage(content="You are a senior investment banking modeling specialist. Provide clear formulas and exact cell citations."),
        HumanMessage(content=prompt)
    ]

    try:
        resp = llm.invoke(messages)
        answer = extract_llm_text(resp).strip()
    except Exception:
        # Fallback calculation summary
        answer = f"Spreadsheet Financial Analysis:\nExtracted {len(metrics_list)} line items across Cap Table and P&L statements. Citations: {', '.join(citations[:3])}"

    return {
        "spreadsheet_data": {"extracted_count": len(metrics_list)},
        "citations": citations,
        "draft_answer": answer,
        "confidence_score": 0.90
    }
