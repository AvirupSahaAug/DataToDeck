"""
NL-to-SQL Node for IPO Copilot
Translates natural language questions into SQLite queries over financial_metrics table,
returning the executed query, structured results, and source citations for auditability.
"""

import sqlite3
import re
from typing import Dict, Any, List
from ipo_copilot.agent.state import AgentState
from ipo_copilot.agent.llm import get_llm, extract_llm_text
from ipo_copilot.ingestion.pipeline import DB_PATH
from langchain_core.messages import SystemMessage, HumanMessage


def nl_to_sql_node(state: AgentState) -> Dict[str, Any]:
    """Generates and executes SQL query on SQLite financial_metrics database."""
    query = state.get("query", "")

    # Schema definition for LLM
    table_schema = """
Table: financial_metrics
Columns:
- id: INTEGER PRIMARY KEY
- entity: TEXT (Company name)
- statement_type: TEXT ('Income Statement', 'Balance Sheet', 'Cash Flow', 'Cap Table')
- metric_name: TEXT ('Total Revenue', 'Gross Profit', 'EBITDA', 'Net Income', 'Cash & Cash Equivalents', etc.)
- raw_metric_label: TEXT (Original label)
- fiscal_period: TEXT ('FY22', 'FY23', 'FY24', '2022', '2023', etc.)
- metric_value: REAL (Numeric value)
- formatted_value: TEXT (e.g. '$14.2M')
- unit: TEXT ('USD', 'INR', 'Percentage', 'Shares')
- source_doc: TEXT ('acme_ipo_model.xlsx', 'acme_drhp.pdf')
- location_ref: TEXT ('Sheet: P&L, Cell: D14', 'Page 42, Table 4.1')
"""

    llm = get_llm()
    prompt = f"""
You are an expert SQL Engineer and Financial Auditor.
Translate the user's natural language question into a clean SQLite SELECT query on the `financial_metrics` table.

Schema:
{table_schema}

User Question: "{query}"

Requirements:
1. Write ONLY a valid SQLite SELECT query.
2. Filter by metric_name and entity using LIKE (e.g. entity LIKE '%Snowflake%') (e.g. `metric_name LIKE '%Revenue%'`).
3. Always include `metric_name`, `fiscal_period`, `metric_value`, `formatted_value`, `source_doc`, and `location_ref` in SELECT for auditability.
4. ORDER BY fiscal_period ASC.

Respond ONLY with the SQL query string inside a ```sql block.
"""

    messages = [
        SystemMessage(content="You are a SQL generator for SQLite. Output ONLY valid SQL."),
        HumanMessage(content=prompt)
    ]

    try:
        resp = llm.invoke(messages)
        sql_text = extract_llm_text(resp).strip()
        if "```sql" in sql_text:
            sql_query = sql_text.split("```sql")[1].split("```")[0].strip()
        elif "```" in sql_text:
            sql_query = sql_text.split("```")[1].split("```")[0].strip()
        else:
            sql_query = sql_text
    except Exception:
        # Fallback heuristic SQL
        sql_query = "SELECT metric_name, fiscal_period, metric_value, formatted_value, source_doc, location_ref FROM financial_metrics ORDER BY fiscal_period ASC LIMIT 10;"

    # Execute query
    results = []
    citations = []
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(sql_query)
        rows = cursor.fetchall()
        conn.close()

        for r in rows:
            d = dict(r)
            results.append(d)
            if "source_doc" in d and "location_ref" in d:
                citations.append(f"[{d['source_doc']} | {d['location_ref']}]")

        # Format tabular answer
        if results:
            lines = [f"**Audit Query:** `{sql_query}`\n\n**Structured Results:**"]
            lines.append("| Metric | Period | Value | Source Document | Location |")
            lines.append("| :--- | :--- | :--- | :--- | :--- |")
            for r in results:
                m_name = r.get("metric_name", "Metric")
                period = r.get("fiscal_period", "")
                val = r.get("formatted_value") or str(r.get("metric_value", ""))
                src = r.get("source_doc", "")
                loc = r.get("location_ref", "")
                lines.append(f"| {m_name} | {period} | **{val}** | {src} | {loc} |")
            answer = "\n".join(lines)
            confidence = 0.95
        else:
            answer = f"**Executed SQL:** `{sql_query}`\n\nNo records matched the criteria in the financial metrics database."
            confidence = 0.60

    except Exception as e:
        answer = f"SQL Execution Error: {str(e)}\nExecuted SQL: `{sql_query}`"
        confidence = 0.20

    return {
        "sql_query": sql_query,
        "sql_result": results,
        "citations": list(set(citations)),
        "draft_answer": answer,
        "confidence_score": confidence
    }
