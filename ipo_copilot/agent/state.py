"""
LangGraph Agent State Schema for IPO Copilot
Tracks query intent, retrieved chunks, executed SQL, spreadsheet calculations,
citations, reconciliation audits, confidence score, and guardrail review flags.
"""

from typing import TypedDict, List, Dict, Any, Optional
from langchain_core.messages import BaseMessage


class AgentState(TypedDict):
    # User Request
    query: str
    entity_name: str
    messages: List[BaseMessage]

    # Routing Intent
    intent: Optional[str]  # PDF_RAG, SPREADSHEET, NL_SQL, LIVE_DATA, RECONCILIATION, MULTI_STEP

    # Node Intermediate Artifacts
    retrieved_chunks: List[Dict[str, Any]]
    sql_query: Optional[str]
    sql_result: Optional[List[Dict[str, Any]]]
    spreadsheet_data: Optional[Dict[str, Any]]
    live_market_data: Optional[Dict[str, Any]]
    reconciliation_findings: Optional[List[Dict[str, Any]]]

    # Generated Output & Citations
    draft_answer: Optional[str]
    citations: List[str]  # Formatted citations (e.g. "[Acme_DRHP.pdf | Page 42]")
    
    # Guardrail Evaluation & Gating
    confidence_score: float
    flagged_for_human_review: bool
    flag_reasons: List[str]
    eval_checks: Dict[str, Any]

    # Final Output Delivered to API / User
    final_response: Optional[Dict[str, Any]]
    error_logs: List[str]
