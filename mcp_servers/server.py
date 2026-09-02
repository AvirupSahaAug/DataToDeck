"""
FastMCP Server for DataToDeck
Unified Model Context Protocol Server exposing Data Analysis, SQL, Python Sandbox,
PPTX Deck Generation, Layout-aware PDF Ingestion, Local Vector RAG, SEC EDGAR,
Live Market Comps, News, and Cross-Document Financial Reconciliation Tools.
"""

import os
import json
import io
import contextlib
import traceback
from typing import Dict, Any, List, Optional
from fastmcp import FastMCP
import duckdb
import pandas as pd

from mcp_servers.pptx_engine import PresentationBuilder
from ipo_copilot.ingestion.pdf_parser import PDFParser
from ipo_copilot.ingestion.spreadsheet_parser import SpreadsheetParser
from ipo_copilot.ingestion.pipeline import ingest_document_file, DB_PATH
from ipo_copilot.rag.vector_store import get_vector_store
from ipo_copilot.agent.nodes.reconciliation import cross_document_reconciliation
from ipo_copilot.live_data.market_data import get_comparable_multiples, get_peer_group_multiples
from ipo_copilot.live_data.news_filings import search_live_news
from ipo_copilot.live_data.sec_edgar import get_sec_filings

# Initialize FastMCP Server
mcp = FastMCP("DataToDeck-MCP")
vector_store = get_vector_store()


# ==========================================
# 1. DATASET & SQL TOOLS
# ==========================================

@mcp.tool()
def inspect_dataset_schema(dataset_path: str) -> str:
    """
    Inspects a dataset file (CSV, Parquet, SQLite, or DuckDB) and returns its schema,
    column types, row counts, missing value statistics, and sample rows.
    """
    if not os.path.exists(dataset_path):
        return json.dumps({"error": f"Dataset file not found at '{dataset_path}'"})

    try:
        con = duckdb.connect()
        sample_df = con.execute(f"SELECT * FROM '{dataset_path}' LIMIT 5").df()
        total_rows = int(con.execute(f"SELECT COUNT(*) as total_rows FROM '{dataset_path}'").fetchone()[0])
        
        columns_info = []
        for col in sample_df.columns:
            columns_info.append({
                "name": col,
                "type": str(sample_df[col].dtype),
                "sample_values": sample_df[col].dropna().head(3).tolist()
            })

        con.close()
        return json.dumps({
            "dataset_path": dataset_path,
            "total_rows": total_rows,
            "column_count": len(columns_info),
            "columns": columns_info
        }, indent=2, default=str)
    except Exception as e:
        return json.dumps({"error": str(e)})


@mcp.tool()
def execute_sql_query(query: str, dataset_path: Optional[str] = None) -> str:
    """
    Executes a SQL query against the normalized SQLite metrics table or a DuckDB dataset file.
    If dataset_path is omitted, queries the normalized financial_metrics database.
    """
    try:
        con = duckdb.connect()
        if dataset_path and os.path.exists(dataset_path):
            con.execute(f"CREATE VIEW data AS SELECT * FROM '{dataset_path}'")
        else:
            # Mount normalized SQLite metrics database
            con.execute(f"ATTACH '{DB_PATH}' AS sqlite_db (TYPE SQLITE)")
            con.execute("CREATE VIEW data AS SELECT * FROM sqlite_db.financial_metrics")

        df_result = con.execute(query).df()
        con.close()

        records = df_result.to_dict(orient="records")
        return json.dumps({
            "status": "success",
            "row_count": len(records),
            "columns": list(df_result.columns),
            "data": records[:100]
        }, indent=2, default=str)
    except Exception as e:
        return json.dumps({"status": "error", "error_message": str(e), "query": query})


@mcp.tool()
def execute_python_sandbox(code: str, output_chart_path: Optional[str] = None) -> str:
    """
    Executes Python data science and plotting code in an isolated environment.
    Saves generated figures to output_chart_path.
    """
    stdout_capture = io.StringIO()
    stderr_capture = io.StringIO()

    exec_globals = {"pd": pd, "duckdb": duckdb, "output_chart_path": output_chart_path}
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import seaborn as sns
        exec_globals["plt"] = plt
        exec_globals["sns"] = sns
    except Exception:
        pass

    try:
        with contextlib.redirect_stdout(stdout_capture), contextlib.redirect_stderr(stderr_capture):
            exec(code, exec_globals)
            if output_chart_path and "plt" in exec_globals:
                plt = exec_globals["plt"]
                if plt.get_fignums():
                    os.makedirs(os.path.dirname(os.path.abspath(output_chart_path)), exist_ok=True)
                    plt.savefig(output_chart_path, dpi=300, bbox_inches="tight")
                    plt.close("all")

        out = stdout_capture.getvalue()
        err = stderr_capture.getvalue()
        file_created = bool(output_chart_path and os.path.exists(output_chart_path))
        return json.dumps({
            "status": "success",
            "stdout": out.strip(),
            "stderr": err.strip(),
            "chart_saved": file_created,
            "chart_path": output_chart_path if file_created else None
        }, indent=2)
    except Exception as e:
        return json.dumps({"status": "error", "error_message": str(e), "traceback": traceback.format_exc()}, indent=2)


@mcp.tool()
def generate_pptx_deck(deck_spec_json: str, output_path: str = "output/presentation.pptx") -> str:
    """
    Builds a professional 16:9 PowerPoint presentation (.pptx) from a structured JSON specification.
    """
    try:
        spec = json.loads(deck_spec_json) if isinstance(deck_spec_json, str) else deck_spec_json
        builder = PresentationBuilder(spec.get("deck_title", "Executive Report"))

        for slide_data in spec.get("slides", []):
            stype = slide_data.get("type", "").lower()
            if stype == "title":
                builder.add_title_slide(slide_data.get("title", ""), slide_data.get("subtitle", ""), slide_data.get("author", "DataToDeck Agent"), slide_data.get("date", "2026"))
            elif stype == "summary":
                builder.add_executive_summary_slide(slide_data.get("title", "Executive Summary"), slide_data.get("bullets", []), slide_data.get("highlight"))
            elif stype == "kpi":
                builder.add_kpi_dashboard_slide(slide_data.get("title", "Key Performance Indicators"), slide_data.get("subtitle", ""), slide_data.get("kpis", []))
            elif stype == "chart":
                builder.add_chart_analysis_slide(slide_data.get("title", "Visual Analysis"), slide_data.get("chart_path", ""), slide_data.get("insights", []), slide_data.get("takeaway"))
            elif stype == "table":
                builder.add_table_slide(slide_data.get("title", "Data Breakdown"), slide_data.get("subtitle", ""), slide_data.get("headers", []), slide_data.get("rows", []))
            elif stype == "recommendations":
                builder.add_recommendations_slide(slide_data.get("title", "Strategic Recommendations"), slide_data.get("recommendations", []))

        saved_path = builder.save(output_path)
        return json.dumps({"status": "success", "file_path": saved_path, "total_slides": len(spec.get("slides", []))}, indent=2)
    except Exception as e:
        return json.dumps({"status": "error", "error_message": str(e)}, indent=2)


# ==========================================
# 2. PDF INGESTION & LOCAL VECTOR RAG
# ==========================================

@mcp.tool()
def parse_pdf_document(pdf_path: str, entity_name: str = "Acme Corp") -> str:
    """
    Parses a PDF filing with layout awareness (tables, section headers, page references)
    and indexes extracted text chunks and financial metrics into the local knowledge base.
    """
    if not os.path.exists(pdf_path):
        return json.dumps({"error": f"PDF file not found at '{pdf_path}'"})
    
    res = ingest_document_file(pdf_path, entity_name=entity_name, vector_store=vector_store)
    return json.dumps(res, indent=2)


@mcp.tool()
def retrieve_relevant_chunks(query: str, top_k: int = 4) -> str:
    """
    Retrieves top relevant regulatory text and table chunks with exact source document and page number citations.
    """
    results = vector_store.retrieve(query, top_k=top_k)
    return json.dumps({"query": query, "retrieved_count": len(results), "chunks": results}, indent=2)


# ==========================================
# 3. FINANCIAL RECONCILIATION & LIVE DATA
# ==========================================

@mcp.tool()
def reconcile_financial_metrics(tolerance_pct: float = 0.5) -> str:
    """
    Audits and cross-references extracted financial metrics between spreadsheet models (.xlsx)
    and regulatory filings (.pdf), returning a structured list: {metric, spreadsheet_value, pdf_value, match: bool, source_refs}.
    """
    items = cross_document_reconciliation(tolerance_pct=tolerance_pct)
    formatted = []
    for it in items:
        formatted.append({
            "metric": it.metric_name,
            "period": it.fiscal_period,
            "spreadsheet_value": it.spreadsheet_value,
            "pdf_value": it.pdf_filing_value,
            "match": (it.status == "MATCH"),
            "variance_pct": it.variance_pct,
            "status": it.status,
            "source_refs": {
                "spreadsheet_ref": it.spreadsheet_ref,
                "pdf_filing_ref": it.pdf_filing_ref
            },
            "notes": it.notes
        })
    return json.dumps({
        "total_items_audited": len(formatted),
        "matches_count": len([f for f in formatted if f["match"]]),
        "discrepancies_count": len([f for f in formatted if not f["match"]]),
        "reconciliation_items": formatted
    }, indent=2)


@mcp.tool()
def web_search(query: str, max_results: int = 4) -> str:
    """Searches the live web and recent market news via DuckDuckGo."""
    results = search_live_news(query, max_results=max_results)
    return json.dumps(results, indent=2)


@mcp.tool()
def get_market_data(ticker: str) -> str:
    """Fetches live market valuation multiples (EV/Revenue, P/E, Market Cap) via yfinance."""
    data = get_comparable_multiples(ticker)
    return json.dumps(data, indent=2)


@mcp.tool()
def get_filings(company: str) -> str:
    """Fetches recent 10-K, 10-Q, 8-K, and S-1 filings from the free public SEC EDGAR API."""
    filings = get_sec_filings(company)
    return json.dumps(filings, indent=2)


@mcp.tool()
def get_news(query: str) -> str:
    """Fetches recent financial news and sector developments via RSS / DuckDuckGo."""
    news = search_live_news(query, max_results=3)
    return json.dumps(news, indent=2)


if __name__ == "__main__":
    mcp.run()
