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

    # Fast heuristic routing rules
    if any(k in q_lower for k in ["reconcile", "reconciliation", "mismatch", "discrepancy", "compare excel and pdf", "spreadsheet vs pdf"]):
        intent = "RECONCILIATION"
    elif any(k in q_lower for k in ["live", "market cap", "peer", "comps", "valuation multiple", "ev/sales", "p/e multiple", "stock price", "news", "trading at", "competitors", "sec", "edgar", "10-k", "10-q", "8-k"]):
        intent = "LIVE_DATA"
    elif any(k in q_lower for k in ["cap table", "shares", "diluted", "ownership %", "series a", "series b", "series c", "esop pool", "post-money", "pre-money", "option pool"]):
        intent = "SPREADSHEET"
    elif any(k in q_lower for k in ["revenue", "ebitda", "gross profit", "net income", "cagr", "fy22", "fy23", "fy24", "growth rate", "how much did", "what was the revenue"]):
        intent = "NL_SQL"
    elif any(k in q_lower for k in ["risk", "litigation", "founder", "promoter", "management", "business overview", "drhp", "prospectus", "use of proceeds", "regulatory"]):
        intent = "PDF_RAG"
    else:
        # LLM classification fallback
        llm = get_llm()
        prompt = f"""
Classify the following query into EXACTLY ONE category:
- 'RECONCILIATION': Cross-referencing/comparing spreadsheet vs regulatory PDF filing.
- 'LIVE_DATA': Current stock market data, SEC filings, peer valuation multiples (EV/EBITDA, P/E), or recent news.
- 'SPREADSHEET': Cap table, shareholder ownership %, diluted shares, or complex model calculations.
- 'NL_SQL': Specific quantitative financial metrics over fiscal periods (Revenue, Net Income, Gross Margin).
- 'PDF_RAG': Qualitative regulatory disclosures, risk factors, litigation, business model, or management.

Query: "{query}"

Respond with ONLY the single category name.
"""
        try:
            resp = llm.invoke([SystemMessage(content="You are a query classifier."), HumanMessage(content=prompt)])
            text = extract_llm_text(resp).strip().upper()
            if "RECONCIL" in text:
                intent = "RECONCILIATION"
            elif "LIVE" in text or "SEC" in text:
                intent = "LIVE_DATA"
            elif "SPREADSHEET" in text or "CAP" in text:
                intent = "SPREADSHEET"
            elif "SQL" in text:
                intent = "NL_SQL"
            else:
                intent = "PDF_RAG"
        except Exception:
            intent = "PDF_RAG"

    return {
        "intent": intent
    }
