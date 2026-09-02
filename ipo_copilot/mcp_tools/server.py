"""
FastMCP Server for IPO Copilot
Exposes RAG retrieval, SQL metric queries, live market comps, and cross-document reconciliation
as standardized Model Context Protocol (MCP) tools for Claude Desktop, Cursor, and MCP clients.
"""

import json
from typing import Optional, Dict, Any, List
from fastmcp import FastMCP
from ipo_copilot.agent.graph import build_ipo_agent_graph
from ipo_copilot.agent.state import AgentState
from ipo_copilot.agent.nodes.reconciliation import cross_document_reconciliation
from ipo_copilot.live_data.market_data import get_comparable_multiples, get_peer_group_multiples
from ipo_copilot.ingestion.pipeline import ingest_document_file
from ipo_copilot.rag.vector_store import get_vector_store

mcp = FastMCP("IPO-Copilot-MCP")
agent_graph = build_ipo_agent_graph()
vector_store = get_vector_store()


@mcp.tool()
def query_ipo_documents(query: str, entity_name: str = "Acme Corp") -> str:
    """
    Submits an analyst inquiry across ingested financial models and regulatory filings.
    Returns the answer with strict page/cell citations, confidence score, and human review flags.
    """
    initial_state: AgentState = {
        "query": query,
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
    final_state = agent_graph.invoke(initial_state)
    return json.dumps(final_state.get("final_response", {}), indent=2)


@mcp.tool()
def reconcile_financial_metrics(tolerance_pct: float = 0.5) -> str:
    """
    Runs a cross-document reconciliation audit between spreadsheet models (.xlsx)
    and regulatory filings (.pdf), identifying variances and audit discrepancies.
    """
    items = cross_document_reconciliation(tolerance_pct=tolerance_pct)
    data = [it.model_dump() for it in items]
    return json.dumps({
        "total_items_audited": len(data),
        "discrepancies_count": len([i for i in data if i["status"] == "DISCREPANCY"]),
        "reconciled_items": data
    }, indent=2)


@mcp.tool()
def fetch_live_peer_multiples(tickers_comma_separated: str = "CRM,NOW,SNOW") -> str:
    """
    Fetches live market valuation multiples (EV/Revenue, P/E, Market Cap) for public peer companies.
    """
    tickers = [t.strip().upper() for t in tickers_comma_separated.split(",") if t.strip()]
    data = get_peer_group_multiples(tickers)
    return json.dumps(data, indent=2)


@mcp.tool()
def ingest_filing_file(filepath: str, entity_name: str = "Acme Corp") -> str:
    """
    Ingests a new spreadsheet (.xlsx/.xls) or regulatory PDF (.pdf) into the IPO Copilot knowledge base.
    """
    res = ingest_document_file(filepath, entity_name=entity_name, vector_store=vector_store)
    return json.dumps(res, indent=2)


if __name__ == "__main__":
    mcp.run()
