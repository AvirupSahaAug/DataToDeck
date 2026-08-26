"""
MCP Client Adapter for LangGraph
Binds Model Context Protocol (MCP) server tools into callable LangChain / LangGraph tool interfaces.
"""

import json
from typing import Optional, Dict, Any
from langchain_core.tools import tool
from mcp_servers.server import (
    inspect_dataset_schema as _inspect_schema,
    execute_sql_query as _execute_sql,
    execute_python_sandbox as _execute_sandbox,
    generate_pptx_deck as _generate_pptx
)


@tool
def tool_inspect_schema(dataset_path: str) -> str:
    """Inspects dataset file schema, column types, and data quality stats."""
    return _inspect_schema(dataset_path)


@tool
def tool_execute_sql(query: str, dataset_path: str) -> str:
    """Executes a DuckDB SQL query against the dataset table alias 'data'."""
    return _execute_sql(query, dataset_path)


@tool
def tool_execute_python_sandbox(code: str, output_chart_path: Optional[str] = None) -> str:
    """Executes Python code for statistical modeling and saves charts (matplotlib/seaborn)."""
    return _execute_sandbox(code, output_chart_path)


@tool
def tool_generate_pptx_deck(deck_spec_json: str, output_path: str = "output/presentation.pptx") -> str:
    """Builds an executive PowerPoint presentation (.pptx) from a structured JSON specification."""
    return _generate_pptx(deck_spec_json, output_path)


# Collection of all MCP tools available to agents
MCP_TOOLS = [
    tool_inspect_schema,
    tool_execute_sql,
    tool_execute_python_sandbox,
    tool_generate_pptx_deck
]
