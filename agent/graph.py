"""
LangGraph Workflow Graph Definition for DataToDeck
Assembles Planner/Router, RAG, SQL Analyst, Reconciliation, Live Data, Presentation, and Critic Guardrail nodes.
"""

from langgraph.graph import StateGraph, START, END
from agent.state import AgentState
from agent.nodes.planner import planner_node
from agent.nodes.sql_analyst import sql_analyst_node
from agent.nodes.code_executor import code_executor_node
from agent.nodes.presentation import presentation_node
from agent.nodes.pdf_rag import pdf_rag_node
from agent.nodes.reconciliation import reconciliation_node
from agent.nodes.live_data import live_data_node
from agent.nodes.critic import critic_node


def route_decision(state: AgentState) -> str:
    """Decides which specialized agent node to execute based on planner intent."""
    intent = state.get("intent", "RAG")
    if intent == "SQL":
        return "sql_analyst"
    elif intent == "RECONCILIATION":
        return "reconciliation"
    elif intent == "LIVE_DATA":
        return "live_data"
    elif intent == "PRESENTATION":
        return "code_executor"
    return "pdf_rag"


def should_refine(state: AgentState) -> str:
    """Conditional routing based on critic evaluation."""
    if state.get("is_approved", False) or state.get("iteration_count", 1) >= 2:
        return END
    # For presentation refinement loop
    if state.get("intent") == "PRESENTATION":
        return "code_executor"
    return END


def build_graph():
    """Builds and compiles the DataToDeck LangGraph StateGraph."""
    workflow = StateGraph(AgentState)

    # 1. Add all Agent Nodes
    workflow.add_node("planner", planner_node)
    workflow.add_node("pdf_rag", pdf_rag_node)
    workflow.add_node("sql_analyst", sql_analyst_node)
    workflow.add_node("reconciliation", reconciliation_node)
    workflow.add_node("live_data", live_data_node)
    workflow.add_node("code_executor", code_executor_node)
    workflow.add_node("presentation", presentation_node)
    workflow.add_node("critic", critic_node)

    # 2. Add Start & Router Edges
    workflow.add_edge(START, "planner")
    workflow.add_conditional_edges(
        "planner",
        route_decision,
        {
            "pdf_rag": "pdf_rag",
            "sql_analyst": "sql_analyst",
            "reconciliation": "reconciliation",
            "live_data": "live_data",
            "code_executor": "code_executor"
        }
    )

    # 3. Presentation sub-pipeline
    workflow.add_edge("code_executor", "presentation")
    workflow.add_edge("presentation", "critic")

    # 4. Analytical & QA Nodes route to Critic
    workflow.add_edge("pdf_rag", "critic")
    workflow.add_edge("sql_analyst", "critic")
    workflow.add_edge("reconciliation", "critic")
    workflow.add_edge("live_data", "critic")

    # 5. Critic conditional loop
    workflow.add_conditional_edges(
        "critic",
        should_refine,
        {
            END: END,
            "code_executor": "code_executor"
        }
    )

    return workflow.compile()
