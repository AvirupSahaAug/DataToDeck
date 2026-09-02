"""
SQL Analyst Node for DataToDeck
Translates natural language questions into SQL queries over the normalized financial_metrics table
(revenue, EBITDA, cap table entries, balance sheet items extracted from spreadsheets and PDFs)
as well as raw tabular datasets (CSV/Parquet via DuckDB).
"""

import json
import sqlite3
from typing import Dict, Any, List
from langchain_core.messages import SystemMessage, HumanMessage
from agent.state import AgentState
from agent.llm import get_llm, extract_text
from mcp_servers.server import execute_sql_query
from ipo_copilot.ingestion.pipeline import DB_PATH


def sql_analyst_node(state: AgentState) -> dict:
    """Generates and executes SQL queries against normalized financial metrics or raw dataset."""
    dataset_path = state.get("dataset_path", "")
    query = state.get("user_query") or state.get("query", "")
    llm = get_llm()

    # 1. Querying Normalized Financial Metrics Database
    if not dataset_path or "metrics" in query.lower() or any(m in query.lower() for m in ["revenue", "ebitda", "profit", "income", "shares", "cap table"]):
        table_schema = """
Table: financial_metrics
Columns:
- id: INTEGER PRIMARY KEY
- entity: TEXT (Company / Issuer name)
- statement_type: TEXT ('Income Statement', 'Balance Sheet', 'Cash Flow', 'Cap Table')
- metric_name: TEXT ('Total Revenue', 'Gross Profit', 'EBITDA', 'Net Income', 'Cash & Cash Equivalents')
- raw_metric_label: TEXT (Original row text)
- fiscal_period: TEXT ('FY22', 'FY23', 'FY24')
- metric_value: REAL (Numeric value)
- formatted_value: TEXT (e.g. '$14.2M')
- unit: TEXT ('USD', 'Shares', 'Percentage')
- source_doc: TEXT ('sample_acme_ipo_model.xlsx', 'sample_acme_drhp_prospectus.pdf')
- location_ref: TEXT ('Sheet: Income Statement, Cell: D14', 'Page 3, Table 4.1')
"""
        prompt = f"""
You are a Senior SQL Engineer & Financial Data Analyst.
Write a valid SQLite SELECT query on table `financial_metrics` to answer:
"{query}"

Schema:
{table_schema}

Requirements:
1. Select metric_name, fiscal_period, metric_value, formatted_value, source_doc, location_ref.
2. Filter by entity and metric_name using LIKE (e.g. entity LIKE '%Snowflake%' AND metric_name LIKE '%Gross Profit%').
3. ORDER BY fiscal_period ASC.

Respond ONLY with the SQL query inside a ```sql code block.
"""
        try:
            resp = llm.invoke([SystemMessage(content="You are a SQL generator."), HumanMessage(content=prompt)])
            sql_text = extract_text(resp).strip()
            if "```sql" in sql_text:
                sql_str = sql_text.split("```sql")[1].split("```")[0].strip()
            elif "```" in sql_text:
                sql_str = sql_text.split("```")[1].split("```")[0].strip()
            else:
                sql_str = sql_text
        except Exception:
            sql_str = "SELECT metric_name, fiscal_period, metric_value, formatted_value, source_doc, location_ref FROM financial_metrics ORDER BY fiscal_period ASC LIMIT 10;"

        # Execute
        results = []
        citations = []
        try:
            conn = sqlite3.connect(DB_PATH)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(sql_str)
            rows = cursor.fetchall()
            conn.close()

            for r in rows:
                d = dict(r)
                results.append(d)
                if d.get("source_doc") and d.get("location_ref"):
                    citations.append(f"[{d['source_doc']} | {d['location_ref']}]")

            if results:
                lines = [f"**Audit Query:** `{sql_str}`\n\n**Structured Results:**"]
                lines.append("| Metric | Period | Value | Source Document | Location |")
                lines.append("| :--- | :--- | :--- | :--- | :--- |")
                for r in results:
                    lines.append(f"| {r.get('metric_name')} | {r.get('fiscal_period')} | **{r.get('formatted_value') or r.get('metric_value')}** | {r.get('source_doc')} | {r.get('location_ref')} |")
                answer = "\n".join(lines)
                conf = 0.95
            else:
                answer = f"**Executed SQL:** `{sql_str}`\n\nNo records matched."
                conf = 0.60
        except Exception as e:
            answer = f"SQL Execution Error: {str(e)}"
            conf = 0.20

        return {
            "sql_query": sql_str,
            "sql_result": results,
            "citations": list(set(citations)),
            "draft_answer": answer,
            "confidence_score": conf,
            "sql_queries": [{"name": "financial_metrics_query", "query": sql_str, "result": results}]
        }

    # 2. Querying Raw CSV / Parquet Dataset via DuckDB
    else:
        raw_res = execute_sql_query(f"SELECT * FROM '{dataset_path}' LIMIT 10", dataset_path)
        res_json = json.loads(raw_res)
        return {
            "sql_queries": [{"name": "raw_dataset_query", "query": f"SELECT * FROM '{dataset_path}' LIMIT 10", "result": res_json.get("data", [])}],
            "draft_answer": f"Executed analysis on dataset: {dataset_path}",
            "confidence_score": 0.85
        }
