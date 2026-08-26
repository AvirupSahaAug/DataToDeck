"""
LangGraph State Schema for DataToDeck
Tracks the complete analytical context, schema metadata, SQL queries, generated charts,
presentation slides specification, critique feedback, and execution history.
"""

from typing import TypedDict, List, Dict, Any, Optional
from langchain_core.messages import BaseMessage


class AgentState(TypedDict):
    # Core User Intent & Execution Messages
    user_query: str
    dataset_path: str
    messages: List[BaseMessage]

    # Analytical Artifacts
    schema_info: Optional[Dict[str, Any]]
    analysis_plan: Optional[List[str]]
    sql_queries: List[Dict[str, Any]]      # [{"name": "...", "query": "...", "result": [...]}]
    summary_metrics: Dict[str, Any]        # {"total_arr": "$14.2M", "churn_rate": "18.2%"}
    generated_charts: List[Dict[str, Any]] # [{"chart_name": "...", "path": "...", "summary": "..."}]

    # Slide Deck & Output Specification
    deck_spec: Optional[Dict[str, Any]]    # Complete JSON spec for python-pptx
    final_pptx_path: Optional[str]
    executive_summary: Optional[str]

    # Evaluation & Refinement Loop
    critique_feedback: Optional[str]
    iteration_count: int
    is_approved: bool
    error_logs: List[str]
