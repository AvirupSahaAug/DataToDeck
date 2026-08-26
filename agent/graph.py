"""
LangGraph Workflow Graph Definition for DataSentinel AI
Assembles multi-agent nodes, state transitions, conditional loops, and checkpointing.
"""

from langgraph.graph import StateGraph, START, END
from agent.state import AgentState
from agent.nodes.planner import planner_node
from agent.nodes.sql_analyst import sql_analyst_node
from agent.nodes.code_executor import code_executor_node
from agent.nodes.presentation import presentation_node
from agent.nodes.critic import critic_node


def should_continue(state: AgentState) -> str:
    """Conditional routing based on critic node evaluation."""
    if state.get("is_approved", False):
        return END
    return "code_executor"


def build_graph():
    """Builds and compiles the LangGraph StateGraph."""
    workflow = StateGraph(AgentState)

    # 1. Add all Agent Nodes
    workflow.add_node("planner", planner_node)
    workflow.add_node("sql_analyst", sql_analyst_node)
    workflow.add_node("code_executor", code_executor_node)
    workflow.add_node("presentation", presentation_node)
    workflow.add_node("critic", critic_node)

    # 2. Add Deterministic Sequence Edges
    workflow.add_edge(START, "planner")
    workflow.add_edge("planner", "sql_analyst")
    workflow.add_edge("sql_analyst", "code_executor")
    workflow.add_edge("code_executor", "presentation")
    workflow.add_edge("presentation", "critic")

    # 3. Add Cyclic Conditional Edge from Critic
    workflow.add_conditional_edges(
        "critic",
        should_continue,
        {
            END: END,
            "code_executor": "code_executor"
        }
    )

    return workflow.compile()
