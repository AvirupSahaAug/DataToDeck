"""
Ingestion Pipeline for IPO Copilot
Coordinates spreadsheet and PDF parsing, loads normalized metrics into SQLite,
and indexes document chunks into the Vector Store.
"""

import os
import sqlite3
from typing import List, Dict, Any, Tuple
from ipo_copilot.ingestion.schema import NormalizedFinancialMetric, DocumentChunk
from ipo_copilot.ingestion.spreadsheet_parser import SpreadsheetParser
from ipo_copilot.ingestion.pdf_parser import PDFParser
from ipo_copilot.rag.vector_store import LocalVectorStore

DB_PATH = "data/ipo_metrics.db"


def init_database(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Initializes SQLite metrics database schema."""
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS financial_metrics (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        entity TEXT NOT NULL,
        statement_type TEXT NOT NULL,
        metric_name TEXT NOT NULL,
        raw_metric_label TEXT,
        fiscal_period TEXT NOT NULL,
        metric_value REAL NOT NULL,
        formatted_value TEXT,
        unit TEXT DEFAULT 'USD',
        source_doc TEXT NOT NULL,
        location_ref TEXT NOT NULL,
        notes TEXT
    );
    """)

    cursor.execute("CREATE INDEX IF NOT EXISTS idx_metric_name ON financial_metrics (metric_name);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_fiscal_period ON financial_metrics (fiscal_period);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_source_doc ON financial_metrics (source_doc);")

    conn.commit()
    return conn


def save_metrics_to_db(metrics: List[NormalizedFinancialMetric], db_path: str = DB_PATH) -> int:
    """Inserts normalized metrics into SQLite."""
    conn = init_database(db_path)
    cursor = conn.cursor()

    inserted = 0
    for m in metrics:
        cursor.execute("""
        INSERT INTO financial_metrics (
            entity, statement_type, metric_name, raw_metric_label,
            fiscal_period, metric_value, formatted_value, unit,
            source_doc, location_ref, notes
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            m.entity, m.statement_type, m.metric_name, m.raw_metric_label,
            m.fiscal_period, m.metric_value, m.formatted_value, m.unit,
            m.source_doc, m.location_ref, m.notes
        ))
        inserted += 1

    conn.commit()
    conn.close()
    return inserted


def ingest_document_file(filepath: str, entity_name: str = "Acme Corp", vector_store: LocalVectorStore = None) -> Dict[str, Any]:
    """Ingests a single file (.xlsx or .pdf) into SQLite and Vector Store."""
    ext = os.path.splitext(filepath)[1].lower()
    metrics: List[NormalizedFinancialMetric] = []
    chunks: List[DocumentChunk] = []

    if ext in [".xlsx", ".xls"]:
        parser = SpreadsheetParser(filepath, entity_name=entity_name)
        metrics, summaries = parser.parse()
    elif ext == ".pdf":
        parser = PDFParser(filepath, entity_name=entity_name)
        chunks, metrics = parser.parse()
    else:
        raise ValueError(f"Unsupported file format: {ext}. Only .xlsx, .xls, and .pdf are supported.")

    inserted_count = 0
    if metrics:
        inserted_count = save_metrics_to_db(metrics)

    indexed_chunks = 0
    if chunks and vector_store:
        indexed_chunks = vector_store.add_chunks(chunks)

    return {
        "filepath": filepath,
        "filename": os.path.basename(filepath),
        "file_type": ext,
        "metrics_extracted": len(metrics),
        "metrics_saved_db": inserted_count,
        "chunks_indexed": indexed_chunks
    }
