"""
LangGraph StateGraph Definition for IPO Copilot
Coordinates router dispatch, specialized financial reasoning nodes, and the guardrail evaluation layer.
"""

from langgraph.graph import StateGraph, START, END
from ipo_copilot.agent.state import AgentState
from ipo_copilot.agent.nodes.router import router_node
from ipo_copilot.agent.nodes.pdf_rag import pdf_rag_node
from ipo_copilot.agent.nodes.spreadsheet import spreadsheet_reasoner_node
from ipo_copilot.agent.nodes.nl_to_sql import nl_to_sql_node
from ipo_copilot.agent.nodes.live_data import live_data_node
from ipo_copilot.agent.nodes.reconciliation import reconciliation_node
from ipo_copilot.agent.nodes.guardrail import guardrail_eval_node


def route_decision(state: AgentState) -> str:
    """Decides which specialized agent node to execute."""
    intent = state.get("intent", "PDF_RAG")
    if intent == "SPREADSHEET":
        return "spreadsheet"
    elif intent == "NL_SQL":
        return "nl_to_sql"
    elif intent == "LIVE_DATA":
        return "live_data"
    elif intent == "RECONCILIATION":
        return "reconciliation"
    return "pdf_rag"


def build_ipo_agent_graph():
    """Builds and compiles the IPO Copilot StateGraph."""
    workflow = StateGraph(AgentState)

    # 1. Add all Agent Nodes
    workflow.add_node("router", router_node)
    workflow.add_node("pdf_rag", pdf_rag_node)
    workflow.add_node("spreadsheet", spreadsheet_reasoner_node)
    workflow.add_node("nl_to_sql", nl_to_sql_node)
    workflow.add_node("live_data", live_data_node)
    workflow.add_node("reconciliation", reconciliation_node)
    workflow.add_node("guardrail", guardrail_eval_node)

    # 2. Add Router Edge
    workflow.add_edge(START, "router")
    workflow.add_conditional_edges(
        "router",
        route_decision,
        {
            "pdf_rag": "pdf_rag",
            "spreadsheet": "spreadsheet",
            "nl_to_sql": "nl_to_sql",
            "live_data": "live_data",
            "reconciliation": "reconciliation"
        }
    )

    # 3. All reasoning nodes route into the Guardrail Evaluation gate
    workflow.add_edge("pdf_rag", "guardrail")
    workflow.add_edge("spreadsheet", "guardrail")
    workflow.add_edge("nl_to_sql", "guardrail")
    workflow.add_edge("live_data", "guardrail")
    workflow.add_edge("reconciliation", "guardrail")

    # 4. Guardrail leads to END
    workflow.add_edge("guardrail", END)

    return workflow.compile()
