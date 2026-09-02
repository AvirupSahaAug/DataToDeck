"""
Live Data Node for IPO Copilot
Fetches current market peer valuation multiples (EV/Revenue, P/E, Market Cap) via yfinance
and recent sector news via DuckDuckGo Search with caching.
"""

import re
from typing import Dict, Any, List
from ipo_copilot.agent.state import AgentState
from ipo_copilot.live_data.market_data import get_comparable_multiples, get_peer_group_multiples
from ipo_copilot.live_data.news_filings import search_live_news


def live_data_node(state: AgentState) -> Dict[str, Any]:
    """Fetches market comps or news based on query."""
    query = state.get("query", "")
    q_lower = query.lower()

    citations = []
    
    # Check if specific tickers are mentioned
    tickers_found = re.findall(r'\b[A-Z]{2,5}\b', query)
    # Filter common non-ticker capital words
    common_words = {"IPO", "DRHP", "SEC", "SEBI", "PDF", "XLSX", "CAGR", "EBITDA", "P&L", "GAAP", "ARR", "MRR", "USD", "INR", "LLM", "RAG", "SQL"}
    candidate_tickers = [t for t in tickers_found if t not in common_words]

    if not candidate_tickers:
        # Default SaaS / Tech comps basket if generic peer query
        candidate_tickers = ["CRM", "NOW", "SNOW"]

    # 1. Market Comps
    if any(k in q_lower for k in ["peer", "comp", "multiple", "ev/sales", "p/e", "market cap", "valuation", "trading"]):
        peer_data = get_peer_group_multiples(candidate_tickers[:4])
        citations.append("[yfinance: Live Exchange Telemetry & Valuation Multiples]")

        lines = [
            "### 📈 Live Public Comparable Valuation Multiples",
            f"**Peer Group Basket:** {', '.join([p['ticker'] for p in peer_data['peers']])}",
            f"- **Average EV/Revenue Multiple:** {peer_data['benchmark_averages']['average_ev_to_revenue']}x",
            f"- **Average P/E Ratio:** {peer_data['benchmark_averages']['average_pe_ratio']}x",
            "\n| Ticker | Company | Market Cap | EV/Revenue | P/E Ratio | Status |",
            "| :--- | :--- | :--- | :--- | :--- | :--- |"
        ]

        for p in peer_data["peers"]:
            mcap = f"${p.get('market_cap', 0)/1e9:.1f}B" if p.get("market_cap") else "N/A"
            ev_rev = f"{p.get('ev_to_revenue')}x" if p.get("ev_to_revenue") else "N/A"
            pe = f"{p.get('trailing_pe')}x" if p.get("trailing_pe") else "N/A"
            lines.append(f"| **{p['ticker']}** | {p.get('short_name')} | {mcap} | {ev_rev} | {pe} | {p.get('status')} |")

        lines.append(f"\n*Source: {citations[0]}*")
        answer = "\n".join(lines)
        return {
            "live_market_data": peer_data,
            "citations": citations,
            "draft_answer": answer,
            "confidence_score": 0.95
        }

    # 2. Live News Search
    else:
        news_items = search_live_news(query, max_results=3)
        citations.append("[DuckDuckGo Live Financial News & Web Search]")
        lines = [f"### 📰 Recent Market & Regulatory News for: '{query}'"]
        for item in news_items:
            lines.append(f"- **{item.get('title')}** ({item.get('source', 'News')})")
            lines.append(f"  {item.get('snippet')}")
            if item.get("url"):
                lines.append(f"  *Link:* {item.get('url')}")

        answer = "\n".join(lines)
        return {
            "live_market_data": {"news": news_items},
            "citations": citations,
            "draft_answer": answer,
            "confidence_score": 0.90
        }
