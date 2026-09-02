"""
FastAPI Application Server for IPO Copilot
Exposes typed REST endpoints for document ingestion, agent queries, cross-document audits, and evaluation.
"""

import os
import sqlite3
from typing import Dict, Any, List
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from ipo_copilot.api.schemas import IngestRequest, IngestResponse, QueryRequest, QueryResponse, ReconciliationResponse, HealthResponse
from ipo_copilot.ingestion.pipeline import ingest_document_file, DB_PATH
from ipo_copilot.rag.vector_store import get_vector_store
from ipo_copilot.agent.graph import build_ipo_agent_graph
from ipo_copilot.agent.state import AgentState
from ipo_copilot.agent.nodes.reconciliation import cross_document_reconciliation

app = FastAPI(
    title="IPO Copilot API",
    description="Agentic Document Intelligence & Reconciliation Engine for IPO Filings & Financial Models",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global LangGraph agent
agent_graph = build_ipo_agent_graph()
vector_store = get_vector_store()


@app.get("/api/health", response_model=HealthResponse)
def health_check():
    """Returns system status, indexed metrics count, and vector store size."""
    db_count = 0
    if os.path.exists(DB_PATH):
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM financial_metrics")
        db_count = cursor.fetchone()[0]
        conn.close()

    llm_mode = "Gemini / Ollama Local Hybrid" if (os.getenv("GEMINI_API_KEY") or os.getenv("OLLAMA_MODEL")) else "Offline Deterministic Engine"

    return HealthResponse(
        status="healthy",
        database_records=db_count,
        vector_store_chunks=len(vector_store.chunks),
        llm_mode=llm_mode
    )


@app.post("/api/ingest", response_model=IngestResponse)
def ingest_documents(req: IngestRequest):
    """Ingests spreadsheets (.xlsx/.xls) and regulatory PDF filings (.pdf)."""
    details = []
    total_metrics = 0
    total_chunks = 0

    for path in req.file_paths:
        if not os.path.exists(path):
            raise HTTPException(status_code=404, detail=f"File not found: '{path}'")
        try:
            res = ingest_document_file(path, entity_name=req.entity_name, vector_store=vector_store)
            details.append(res)
            total_metrics += res["metrics_saved_db"]
            total_chunks += res["chunks_indexed"]
        except Exception as e:
            details.append({"filepath": path, "error": str(e)})

    return IngestResponse(
        status="success",
        documents_ingested=len(details),
        total_metrics_saved=total_metrics,
        total_chunks_indexed=total_chunks,
        details=details
    )


@app.post("/api/query", response_model=QueryResponse)
def query_agent(req: QueryRequest):
    """Submits an analyst query to the LangGraph multi-agent pipeline."""
    initial_state: AgentState = {
        "query": req.query,
        "entity_name": req.entity_name,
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

    try:
        final_state = agent_graph.invoke(initial_state)
        resp = final_state.get("final_response", {})
        
        return QueryResponse(
            query=resp.get("query", req.query),
            intent=resp.get("intent", "PDF_RAG"),
            answer=resp.get("answer", "No answer generated."),
            formatted_answer=resp.get("formatted_answer", resp.get("answer", "")),
            citations=resp.get("citations", []),
            confidence_score=resp.get("confidence_score", 0.8),
            flagged_for_human_review=resp.get("flagged_for_human_review", False),
            flag_reasons=resp.get("flag_reasons", []),
            eval_checks=resp.get("eval_checks", {})
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent Execution Error: {str(e)}")


@app.get("/api/reconcile", response_model=ReconciliationResponse)
def get_reconciliation_report():
    """Runs cross-document reconciliation and returns line-by-line variances."""
    items = cross_document_reconciliation()
    matches = len([i for i in items if i.status == "MATCH"])
    discrepancies = len([i for i in items if i.status == "DISCREPANCY"])

    return ReconciliationResponse(
        total_items_scanned=len(items),
        reconciled_matches=matches,
        flagged_discrepancies=discrepancies,
        items=[i.model_dump() for i in items]
    )


@app.get("/api/eval/report")
def get_evaluation_report():
    """Runs the benchmark evaluation against eval_qa_dataset.json."""
    from ipo_copilot.eval.benchmark import run_benchmark_evaluation
    report = run_benchmark_evaluation()
    return report
