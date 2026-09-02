"""
LangGraph State Schema for DataToDeck
Unified state tracking user query, schema metadata, SQL queries, RAG retrieved chunks,
spreadsheet metrics, cross-document reconciliation, live market data, presentation deck specifications,
critic evaluation, and guardrail review status.
"""

from typing import TypedDict, List, Dict, Any, Optional
from langchain_core.messages import BaseMessage


class AgentState(TypedDict):
    # Core User Query & Inputs
    user_query: str
    query: Optional[str]
    dataset_path: Optional[str]
    entity_name: Optional[str]
    messages: List[BaseMessage]

    # Intent Classification & Plan
    intent: Optional[str]  # 'RAG', 'SQL', 'RECONCILIATION', 'LIVE_DATA', 'PRESENTATION'
    analysis_plan: Optional[List[str]]
    schema_info: Optional[Dict[str, Any]]

    # Intermediate Results
    retrieved_chunks: List[Dict[str, Any]]
    sql_queries: List[Dict[str, Any]]
    sql_query: Optional[str]
    sql_result: Optional[List[Dict[str, Any]]]
    spreadsheet_data: Optional[Dict[str, Any]]
    live_market_data: Optional[Dict[str, Any]]
    reconciliation_findings: Optional[List[Dict[str, Any]]]
    summary_metrics: Dict[str, Any]
    generated_charts: List[Dict[str, Any]]

    # Presentation Deck Specs
    deck_spec: Optional[Dict[str, Any]]
    final_pptx_path: Optional[str]
    executive_summary: Optional[str]

    # Generated Output & Citations
    draft_answer: Optional[str]
    citations: List[str]
    
    # Evaluation, Guardrail & Critic Loop
    confidence_score: float
    flagged_for_human_review: bool
    flag_reasons: List[str]
    eval_report: Optional[Dict[str, Any]]
    critique_feedback: Optional[str]
    iteration_count: int
    is_approved: bool

    # Final Output Delivery
    final_response: Optional[Dict[str, Any]]
    error_logs: List[str]
