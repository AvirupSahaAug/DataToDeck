"""
Unit tests for evaluation rubrics and guardrail review barrier.
"""

import pytest
from ipo_copilot.agent.graph import build_ipo_agent_graph
from ipo_copilot.agent.state import AgentState


def test_guardrail_flags_unanswerable_query():
    graph = build_ipo_agent_graph()

    state: AgentState = {
        "query": "What will Acme Corp's net income be in the year 2045 and what will the stock price be in 2050?",
        "entity_name": "Acme Corp",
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

    final_state = graph.invoke(state)
    resp = final_state.get("final_response", {})

    # Must be gated for human review
    assert resp.get("flagged_for_human_review") is True
    assert len(resp.get("flag_reasons", [])) > 0
