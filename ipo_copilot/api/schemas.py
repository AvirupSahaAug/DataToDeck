"""
Pydantic API Schemas for IPO Copilot
Typed requests and responses for document ingestion, query execution, reconciliation, and evaluation.
"""

from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class IngestRequest(BaseModel):
    file_paths: List[str] = Field(..., description="List of absolute or relative filepaths to .xlsx or .pdf documents")
    entity_name: str = Field(default="Acme Corp", description="Target company or issuer name")


class IngestResponse(BaseModel):
    status: str
    documents_ingested: int
    total_metrics_saved: int
    total_chunks_indexed: int
    details: List[Dict[str, Any]]


class QueryRequest(BaseModel):
    query: str = Field(..., description="Analyst query (e.g. 'What was revenue in FY23 vs FY24?' or 'Reconcile EBITDA')")
    entity_name: str = Field(default="Acme Corp", description="Target entity name")


class QueryResponse(BaseModel):
    query: str
    intent: str
    answer: str
    formatted_answer: str
    citations: List[str]
    confidence_score: float
    flagged_for_human_review: bool
    flag_reasons: List[str]
    eval_checks: Dict[str, Any]


class ReconciliationResponse(BaseModel):
    total_items_scanned: int
    reconciled_matches: int
    flagged_discrepancies: int
    items: List[Dict[str, Any]]


class HealthResponse(BaseModel):
    status: str
    database_records: int
    vector_store_chunks: int
    llm_mode: str
