"""
SQL Analyst Node: Generates and executes DuckDB SQL queries dynamically based on dataset schema.
"""

import json
from langchain_core.messages import SystemMessage, HumanMessage
from agent.state import AgentState
from agent.llm import get_llm, extract_text
from mcp_servers.server import execute_sql_query


def sql_analyst_node(state: AgentState) -> dict:
    """Writes and executes SQL queries for data aggregation."""
    dataset_path = state.get("dataset_path", "data/saas_metrics.csv")
    schema_info = state.get("schema_info", {})
    analysis_plan = state.get("analysis_plan", [])
    user_query = state.get("user_query", "")

    columns_list = [c["name"] for c in schema_info.get("columns", [])]
    llm = get_llm()

    prompt = f"""
You are an expert Data Analyst & SQL Engineer.
Table name to query is 'data'.
Available Columns in table 'data': {columns_list}
Note: If column names contain dots (like "AAPL.Close" or "AAPL.Volume"), wrap them in double quotes like `"AAPL.Close"`.

Dataset Schema Details:
{json.dumps(schema_info, indent=2)}

Analysis Plan:
{json.dumps(analysis_plan, indent=2)}

User Goal: {user_query}

Write 2-3 DuckDB SQL queries using ONLY the real columns present in the schema:
1. High-level metric aggregation / overall summary query (name: 'overall_kpis').
2. Grouping or categorical breakdown query (name: 'breakdown_analysis').
3. Trend, volatility, or distribution query (name: 'trend_analysis').

Respond ONLY with a JSON array of query objects:
[
  {{
    "name": "overall_kpis",
    "query": "SELECT COUNT(*) as total_records FROM data"
  }},
  {{
    "name": "breakdown_analysis",
    "query": "SELECT ... FROM data"
  }}
]
"""

    messages = [
        SystemMessage(content="You are a senior SQL analyst. Return ONLY valid JSON array without extraneous markdown."),
        HumanMessage(content=prompt)
    ]

    try:
        response = llm.invoke(messages)
        content = extract_text(response).strip()
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()
        
        parsed = json.loads(content.strip())
        if isinstance(parsed, list) and all(isinstance(x, dict) for x in parsed):
            queries_to_run = parsed
        else:
            queries_to_run = [{"name": "overall_kpis", "query": "SELECT COUNT(*) as total_records FROM data"}]
    except Exception:
        queries_to_run = [{"name": "overall_kpis", "query": "SELECT COUNT(*) as total_records FROM data"}]

    executed_queries = []
    summary_metrics = {}

    for q in queries_to_run:
        q_name = q.get("name", "query")
        q_sql = q.get("query", "")
        raw_res = execute_sql_query(q_sql, dataset_path)
        res_json = json.loads(raw_res)

        executed_queries.append({
            "name": q_name,
            "query": q_sql,
            "result": res_json.get("data", []),
            "status": res_json.get("status", "error")
        })

        if q_name == "overall_kpis" and res_json.get("data"):
            first_row = res_json["data"][0]
            summary_metrics = first_row

    return {
        "sql_queries": executed_queries,
        "summary_metrics": summary_metrics
    }
