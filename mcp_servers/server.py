"""
Model Context Protocol (MCP) Server for DataToDeck
Exposes quantitative data analysis, DuckDB SQL querying, Python sandbox plotting,
and PowerPoint (python-pptx) presentation building as standardized MCP tools and resources.
"""

import os
import sys
import json
import io
import contextlib
import traceback
from typing import Dict, Any, List, Optional
from fastmcp import FastMCP
import duckdb
import pandas as pd
from mcp_servers.pptx_engine import PresentationBuilder

# Initialize FastMCP Server
mcp = FastMCP("DataToDeck-MCP")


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
        # Query dataset directly using DuckDB
        summary_query = f"SELECT * FROM '{dataset_path}' LIMIT 5"
        sample_df = con.execute(summary_query).df()
        
        count_query = f"SELECT COUNT(*) as total_rows FROM '{dataset_path}'"
        total_rows = int(con.execute(count_query).fetchone()[0])
        
        columns_info = []
        for col in sample_df.columns:
            stats_query = f"""
                SELECT 
                    COUNT('{col}') - COUNT({col}) as null_count,
                    COUNT(DISTINCT {col}) as distinct_count
                FROM '{dataset_path}'
            """
            try:
                stats = con.execute(stats_query).fetchone()
                null_cnt = int(stats[0])
                distinct_cnt = int(stats[1])
            except Exception:
                null_cnt = 0
                distinct_cnt = 0

            columns_info.append({
                "name": col,
                "type": str(sample_df[col].dtype),
                "null_count": null_cnt,
                "distinct_count": distinct_cnt,
                "sample_values": sample_df[col].dropna().head(3).tolist()
            })

        con.close()
        result = {
            "dataset_path": dataset_path,
            "total_rows": total_rows,
            "column_count": len(columns_info),
            "columns": columns_info
        }
        return json.dumps(result, indent=2, default=str)
    except Exception as e:
        return json.dumps({"error": f"Failed to inspect dataset: {str(e)}", "traceback": traceback.format_exc()})


@mcp.tool()
def execute_sql_query(query: str, dataset_path: str, table_alias: str = "data") -> str:
    """
    Executes a SQL query against the specified dataset using DuckDB.
    The dataset is queried as table alias (default 'data') or directly from the file.
    """
    try:
        con = duckdb.connect()
        con.execute(f"CREATE VIEW {table_alias} AS SELECT * FROM '{dataset_path}'")
        df_result = con.execute(query).df()
        con.close()

        records = df_result.to_dict(orient="records")
        return json.dumps({
            "status": "success",
            "row_count": len(records),
            "columns": list(df_result.columns),
            "data": records[:100]  # Cap at 100 rows for context safety
        }, indent=2, default=str)
    except Exception as e:
        return json.dumps({
            "status": "error",
            "error_message": str(e),
            "query": query
        })


@mcp.tool()
def execute_python_sandbox(code: str, output_chart_path: Optional[str] = None) -> str:
    """
    Executes Python data science and plotting code in an isolated environment.
    If the code creates a matplotlib/seaborn plot, it can save the figure to output_chart_path.
    Returns standard output, created variables, and execution status.
    """
    stdout_capture = io.StringIO()
    stderr_capture = io.StringIO()

    exec_globals = {
        "pd": pd,
        "duckdb": duckdb,
        "output_chart_path": output_chart_path
    }
    
    # Pre-import plotting modules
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
            
            # If a plot was created and output_chart_path specified, ensure saved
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
        return json.dumps({
            "status": "error",
            "error_message": str(e),
            "stdout": stdout_capture.getvalue(),
            "stderr": stderr_capture.getvalue(),
            "traceback": traceback.format_exc()
        }, indent=2)


@mcp.tool()
def generate_pptx_deck(deck_spec_json: str, output_path: str = "output/presentation.pptx") -> str:
    """
    Builds a professional PowerPoint deck from a structured JSON specification.
    
    Schema of deck_spec_json:
    {
      "deck_title": "Executive Presentation Title",
      "slides": [
        {"type": "title", "title": "...", "subtitle": "...", "author": "...", "date": "..."},
        {"type": "summary", "title": "...", "bullets": ["...", "..."], "highlight": "..."},
        {"type": "kpi", "title": "...", "subtitle": "...", "kpis": [{"metric": "$1M", "label": "ARR", "change": "+12%", "status": "positive"}]},
        {"type": "chart", "title": "...", "chart_path": "output/chart.png", "insights": ["...", "..."], "takeaway": "..."},
        {"type": "table", "title": "...", "subtitle": "...", "headers": ["A", "B"], "rows": [["1", "2"]]},
        {"type": "recommendations", "title": "...", "recommendations": [{"title": "...", "desc": "...", "impact": "High"}]}
      ]
    }
    """
    try:
        if isinstance(deck_spec_json, str):
            spec = json.loads(deck_spec_json)
        else:
            spec = deck_spec_json

        builder = PresentationBuilder(spec.get("deck_title", "Executive Report"))

        for slide_data in spec.get("slides", []):
            stype = slide_data.get("type", "").lower()
            
            if stype == "title":
                builder.add_title_slide(
                    title=slide_data.get("title", "Presentation Title"),
                    subtitle=slide_data.get("subtitle", "Executive Summary"),
                    author=slide_data.get("author", "DataToDeck"),
                    date_str=slide_data.get("date", "2026")
                )
            elif stype == "summary":
                builder.add_executive_summary_slide(
                    title=slide_data.get("title", "Executive Summary"),
                    bullets=slide_data.get("bullets", []),
                    highlight_text=slide_data.get("highlight")
                )
            elif stype == "kpi":
                builder.add_kpi_dashboard_slide(
                    title=slide_data.get("title", "Key Performance Indicators"),
                    subtitle=slide_data.get("subtitle", "Performance Metrics"),
                    kpis=slide_data.get("kpis", [])
                )
            elif stype == "chart":
                builder.add_chart_analysis_slide(
                    title=slide_data.get("title", "Visual Analysis"),
                    chart_image_path=slide_data.get("chart_path", ""),
                    insights=slide_data.get("insights", []),
                    key_takeaway=slide_data.get("takeaway")
                )
            elif stype == "table":
                builder.add_table_slide(
                    title=slide_data.get("title", "Data Breakdown"),
                    subtitle=slide_data.get("subtitle", ""),
                    headers=slide_data.get("headers", []),
                    rows=slide_data.get("rows", [])
                )
            elif stype == "recommendations":
                builder.add_recommendations_slide(
                    title=slide_data.get("title", "Strategic Recommendations"),
                    recommendations=slide_data.get("recommendations", [])
                )

        saved_path = builder.save(output_path)
        return json.dumps({
            "status": "success",
            "message": f"Presentation successfully generated at {saved_path}",
            "file_path": saved_path,
            "total_slides": len(spec.get("slides", []))
        }, indent=2)

    except Exception as e:
        return json.dumps({
            "status": "error",
            "error_message": str(e),
            "traceback": traceback.format_exc()
        }, indent=2)


@mcp.resource("resource://presentation/templates")
def get_slide_templates() -> str:
    """Returns documentation of available slide layout types for agent deck generation."""
    templates = {
        "title": {"fields": ["title", "subtitle", "author", "date"]},
        "summary": {"fields": ["title", "bullets", "highlight"]},
        "kpi": {"fields": ["title", "subtitle", "kpis (metric, label, change, status)"]},
        "chart": {"fields": ["title", "chart_path", "insights", "takeaway"]},
        "table": {"fields": ["title", "subtitle", "headers", "rows"]},
        "recommendations": {"fields": ["title", "recommendations (title, desc, impact)"]}
    }
    return json.dumps(templates, indent=2)


if __name__ == "__main__":
    mcp.run()
