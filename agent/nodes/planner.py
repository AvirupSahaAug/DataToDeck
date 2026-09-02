"""
Planner & Router Node for DataToDeck
Classifies query intent (RAG, SQL, RECONCILIATION, LIVE_DATA, PRESENTATION),
inspects schema/documents, and generates a structured analytical roadmap.
"""

import os
import json
import re
from langchain_core.messages import SystemMessage, HumanMessage
from agent.state import AgentState
from agent.llm import get_llm, extract_text
from mcp_servers.server import inspect_dataset_schema


def planner_node(state: AgentState) -> dict:
    """Inspects context, classifies intent, and constructs analytical roadmap."""
    dataset_path = state.get("dataset_path", "")
    query = state.get("user_query") or state.get("query", "Analyze financial metrics")
    q_lower = query.lower()

    schema_info = {}
    if dataset_path and os.path.exists(dataset_path):
        try:
            raw_schema = inspect_dataset_schema(dataset_path)
            schema_info = json.loads(raw_schema)
        except Exception:
            pass

    # 1. Intent Classification
    if any(k in q_lower for k in ["reconcile", "reconciliation", "mismatch", "discrepancy", "compare excel and pdf", "spreadsheet vs pdf"]):
        intent = "RECONCILIATION"
    elif any(k in q_lower for k in ["live", "market cap", "peer", "comps", "valuation multiple", "ev/sales", "p/e multiple", "stock price", "news", "trading at", "sec", "edgar"]):
        intent = "LIVE_DATA"
    elif any(k in q_lower for k in ["deck", "presentation", "slides", "powerpoint", "pptx"]) or (dataset_path and dataset_path.endswith(".csv")):
        intent = "PRESENTATION"
    elif any(k in q_lower for k in ["revenue", "ebitda", "gross profit", "net income", "cagr", "fy22", "fy23", "fy24", "growth rate", "how much did", "what was the revenue"]):
        intent = "SQL"
    elif any(k in q_lower for k in ["risk", "litigation", "founder", "promoter", "management", "drhp", "prospectus", "use of proceeds"]):
        intent = "RAG"
    else:
        intent = "RAG"

    # 2. Roadmap Steps
    plan_steps = [
        f"Route analyst query to {intent} execution engine",
        "Extract grounded factual figures and calculate variances",
        "Enforce source traceability and citation indices",
        "Validate via Critic guardrail layer"
    ]

    return {
        "intent": intent,
        "schema_info": schema_info,
        "analysis_plan": plan_steps,
        "query": query,
        "user_query": query,
        "iteration_count": state.get("iteration_count", 0) + 1
    }
