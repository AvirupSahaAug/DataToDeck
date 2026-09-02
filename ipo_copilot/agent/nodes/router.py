"""
Router Node for DataToDeck
Classifies incoming analyst queries and routes to the appropriate specialized node.
"""

import re
from typing import Dict, Any
from ipo_copilot.agent.state import AgentState
from ipo_copilot.agent.llm import get_llm, extract_llm_text
from langchain_core.messages import SystemMessage, HumanMessage


def router_node(state: AgentState) -> Dict[str, Any]:
    """Classifies query intent into [PDF_RAG, SPREADSHEET, NL_SQL, LIVE_DATA, RECONCILIATION]."""
    query = state.get("query", "").strip()
    q_lower = query.lower()

    # 1. Reconciliation Queries
    if any(k in q_lower for k in ["reconcile", "reconciliation", "mismatch", "discrepancy", "compare excel and pdf", "spreadsheet vs pdf"]):
        intent = "RECONCILIATION"
    # 2. Ingested Regulatory Filings Disclosures & Risk Factors (PDF RAG)
    elif any(k in q_lower for k in ["risk", "litigation", "founder", "promoter", "management", "business overview", "drhp", "prospectus", "use of proceeds", "regulatory risk", "disclosed in"]):
        intent = "PDF_RAG"
    # 3. Live Telemetry & External SEC Lookups
    elif any(k in q_lower for k in ["live", "market cap", "peer", "comps", "valuation multiple", "ev/sales", "p/e multiple", "stock price", "news", "trading at", "competitors", "fetch recent sec", "sec edgar filings"]):
        intent = "LIVE_DATA"
    # 4. Cap Table Dilution
    elif any(k in q_lower for k in ["cap table", "shares", "diluted", "ownership %", "series a", "series b", "series c", "esop pool", "post-money", "pre-money", "option pool"]):
        intent = "SPREADSHEET"
    # 5. Financial Metrics NL-to-SQL
    elif any(k in q_lower for k in ["revenue", "ebitda", "gross profit", "net income", "cagr", "fy22", "fy23", "fy24", "growth rate", "how much did", "what was the revenue"]):
        intent = "NL_SQL"
    else:
        # LLM fallback
        intent = "PDF_RAG"

    return {
        "intent": intent
    }
