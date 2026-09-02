"""
Unit tests for spreadsheet & PDF ingestion into SQLite and Vector Store.
"""

import os
import sqlite3
import pytest
from ipo_copilot.ingestion.spreadsheet_parser import SpreadsheetParser
from ipo_copilot.ingestion.pdf_parser import PDFParser
from ipo_copilot.ingestion.pipeline import ingest_document_file, DB_PATH
from ipo_copilot.rag.vector_store import get_vector_store


def test_spreadsheet_parsing():
    excel_path = "data/sample_acme_ipo_model.xlsx"
    assert os.path.exists(excel_path)

    parser = SpreadsheetParser(excel_path, entity_name="Acme Corp")
    metrics, summaries = parser.parse()

    assert len(metrics) > 20
    assert "Cap Table" in summaries
    assert "Income Statement" in summaries
    assert any(m.metric_name == "Total Revenue" for m in metrics)
    assert any(m.statement_type == "Cap Table" for m in metrics)


def test_pdf_parsing():
    pdf_path = "data/sample_acme_drhp_prospectus.pdf"
    assert os.path.exists(pdf_path)

    parser = PDFParser(pdf_path, entity_name="Acme Corp")
    chunks, metrics = parser.parse()

    assert len(chunks) >= 3
    assert any("Customer Concentration Risk" in c.content for c in chunks)
    assert any(c.page_number == 2 for c in chunks)


def test_end_to_end_ingestion():
    vs = get_vector_store()
    res1 = ingest_document_file("data/sample_acme_ipo_model.xlsx", entity_name="Acme Corp", vector_store=vs)
    res2 = ingest_document_file("data/sample_acme_drhp_prospectus.pdf", entity_name="Acme Corp", vector_store=vs)

    assert res1["metrics_saved_db"] > 0
    assert len(vs.chunks) >= 3
