"""
Live Data Node for DataToDeck
Fetches live peer valuation multiples (yfinance), SEC EDGAR filings, DuckDuckGo search,
and RSS financial news with in-memory TTL caching and graceful fallback.
"""

import re
from typing import Dict, Any, List
from agent.state import AgentState
from ipo_copilot.live_data.market_data import get_comparable_multiples, get_peer_group_multiples
from ipo_copilot.live_data.news_filings import search_live_news
from ipo_copilot.live_data.sec_edgar import get_sec_filings


def live_data_node(state: AgentState) -> Dict[str, Any]:
    """Fetches real-time market comps, SEC filings, or live news based on query."""
    query = state.get("user_query") or state.get("query", "")
    q_lower = query.lower()
    citations = []

    # Detect SEC filing inquiries
    if any(k in q_lower for k in ["sec", "edgar", "10-k", "10-q", "8-k", "s-1"]):
        tickers_found = re.findall(r'\b[A-Z]{2,5}\b', query)
        target_co = tickers_found[0] if tickers_found else "AAPL"
        filings = get_sec_filings(target_co)
        citations.append("[SEC EDGAR: Free Public Submissions API]")

        lines = [f"### 📋 Public SEC EDGAR Regulatory Filings for {target_co}:"]
        lines.append("| Form | Filing Date | Description | Link |")
        lines.append("| :--- | :--- | :--- | :--- |")
        for f in filings:
            lines.append(f"| **{f.get('form')}** | {f.get('filing_date')} | {f.get('description')} | [View SEC Document]({f.get('url')}) |")
        
        return {
            "live_market_data": {"sec_filings": filings},
            "citations": citations,
            "draft_answer": "\n".join(lines),
            "confidence_score": 0.95
        }

    # Detect Market Comps / Peer Multiples
    elif any(k in q_lower for k in ["peer", "comp", "multiple", "ev/sales", "ev/revenue", "p/e", "market cap", "valuation", "trading at", "stock price"]):
        tickers_found = re.findall(r'\b[A-Z]{2,5}\b', query)
        common_words = {"IPO", "DRHP", "SEC", "SEBI", "PDF", "XLSX", "CAGR", "EBITDA", "P&L", "GAAP", "ARR", "MRR", "USD", "INR", "LLM", "RAG", "SQL"}
        candidate_tickers = [t for t in tickers_found if t not in common_words]
        if not candidate_tickers:
            candidate_tickers = ["CRM", "NOW", "SNOW"]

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

        return {
            "live_market_data": peer_data,
            "citations": citations,
            "draft_answer": "\n".join(lines),
            "confidence_score": 0.95
        }

    # Live News & Web Search
    else:
        news_items = search_live_news(query, max_results=3)
        citations.append("[DuckDuckGo Live Financial News & Web Search]")
        lines = [f"### 📰 Recent Market & Regulatory News for: '{query}'"]
        for item in news_items:
            lines.append(f"- **{item.get('title')}** ({item.get('source', 'News')})")
            lines.append(f"  {item.get('snippet')}")
            if item.get("url"):
                lines.append(f"  *Link:* {item.get('url')}")

        return {
            "live_market_data": {"news": news_items},
            "citations": citations,
            "draft_answer": "\n".join(lines),
            "confidence_score": 0.90
        }
