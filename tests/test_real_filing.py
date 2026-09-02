"""
Integration and End-to-End Tests for Real-World SEC 10-K Filings (Snowflake Inc. NYSE: SNOW).
Verifies that DataToDeck generalizes cleanly beyond synthetic fixtures.
"""

import os
import pytest
from ipo_copilot.ingestion.pdf_parser import PDFParser
from ipo_copilot.ingestion.spreadsheet_parser import SpreadsheetParser
from ipo_copilot.ingestion.pipeline import ingest_document_file, DB_PATH
from ipo_copilot.rag.vector_store import get_vector_store
from ipo_copilot.agent.nodes.reconciliation import cross_document_reconciliation
from ipo_copilot.agent.graph import build_ipo_agent_graph
from ipo_copilot.agent.state import AgentState
from ipo_copilot.live_data.market_data import get_comparable_multiples


def test_real_10k_pdf_ingestion():
    pdf_path = "data/real_filing_snow.pdf"
    assert os.path.exists(pdf_path)

    parser = PDFParser(pdf_path, entity_name="Snowflake Inc")
    chunks, metrics = parser.parse()

    assert len(chunks) >= 2
    assert any("Public Cloud Infrastructure Dependency" in c.content for c in chunks)
    assert any("ITEM 1" in c.section_title for c in chunks)


def test_real_spreadsheet_model_ingestion():
    excel_path = "data/real_filing_snow_model.xlsx"
    assert os.path.exists(excel_path)

    parser = SpreadsheetParser(excel_path, entity_name="Snowflake Inc")
    metrics, summaries = parser.parse()

    assert len(metrics) >= 8
    assert any("Gross Profit" in m.metric_name for m in metrics)


def test_real_filing_reconciliation():
    vs = get_vector_store()
    ingest_document_file("data/real_filing_snow_model.xlsx", entity_name="Snowflake Inc", vector_store=vs)
    ingest_document_file("data/real_filing_snow.pdf", entity_name="Snowflake Inc", vector_store=vs)

    items = cross_document_reconciliation(entity_filter="Snowflake Inc")
    assert len(items) >= 4

    # Verify that clean matches exist for real financial figures
    matches = [i for i in items if i.status == "MATCH"]
    assert len(matches) >= 3
    assert any("Gross Profit" in m.metric_name for m in matches)
    assert any("Operating Loss" in m.metric_name for m in matches)


def test_real_filing_rag_query():
    graph = build_ipo_agent_graph()

    state: AgentState = {
        "query": "What public cloud infrastructure dependencies are disclosed in Snowflake's 10-K filing?",
        "entity_name": "Snowflake Inc",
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

    assert resp.get("intent") == "PDF_RAG"
    assert "Amazon Web Services" in resp.get("answer", "") or "AWS" in resp.get("answer", "")
    assert len(resp.get("citations", [])) > 0


def test_real_filing_live_comps():
    market_data = get_comparable_multiples("SNOW")
    assert market_data["ticker"] == "SNOW"
    assert market_data["short_name"] is not None
