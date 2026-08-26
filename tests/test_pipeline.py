"""
Unit and Integration Tests for DataToDeck AI
Tests MCP server tools, PPTX generation engine, and LangGraph workflow.
"""

import os
import json
import pytest
from mcp_servers.server import (
    inspect_dataset_schema,
    execute_sql_query,
    execute_python_sandbox,
    generate_pptx_deck
)
from mcp_servers.pptx_engine import PresentationBuilder
from agent.graph import build_graph
from agent.state import AgentState


def test_inspect_dataset_schema():
    dataset_path = "data/saas_metrics.csv"
    res = inspect_dataset_schema(dataset_path)
    data = json.loads(res)
    assert "total_rows" in data
    assert data["total_rows"] > 0
    assert "columns" in data
    assert any(c["name"] == "is_churned" for c in data["columns"])


def test_execute_sql_query():
    dataset_path = "data/saas_metrics.csv"
    query = "SELECT COUNT(*) as total, AVG(is_churned) as churn_rate FROM data"
    res = execute_sql_query(query, dataset_path)
    data = json.loads(res)
    assert data["status"] == "success"
    assert len(data["data"]) == 1
    assert "churn_rate" in data["data"][0]


def test_pptx_builder_all_slides(tmp_path):
    output_file = str(tmp_path / "test_deck.pptx")
    builder = PresentationBuilder("Test Presentation")
    
    # Test all slide types
    builder.add_title_slide("Title Slide", "Subtitle", "Test Author", "2026")
    builder.add_executive_summary_slide("Summary Slide", ["Point 1", "Point 2"], "Key Highlight")
    builder.add_kpi_dashboard_slide("KPI Slide", "Metrics", [
        {"metric": "$10M", "label": "Revenue", "change": "+10%", "status": "positive"}
    ])
    builder.add_table_slide("Table Slide", "Table Subtitle", ["Col A", "Col B"], [["1", "2"], ["3", "4"]])
    builder.add_recommendations_slide("Recommendations", [
        {"title": "Action 1", "desc": "Description 1", "impact": "High"}
    ])
    
    saved = builder.save(output_file)
    assert os.path.exists(saved)
    assert os.path.getsize(saved) > 10000


def test_langgraph_pipeline_structure():
    graph = build_graph()
    assert graph is not None

    initial_state: AgentState = {
        "user_query": "Test query for customer churn",
        "dataset_path": "data/saas_metrics.csv",
        "messages": [],
        "schema_info": None,
        "analysis_plan": None,
        "sql_queries": [],
        "summary_metrics": {},
        "generated_charts": [],
        "deck_spec": None,
        "final_pptx_path": None,
        "executive_summary": None,
        "critique_feedback": None,
        "iteration_count": 0,
        "is_approved": False,
        "error_logs": []
    }

    # Run workflow
    final_state = graph.invoke(initial_state)
    assert final_state["final_pptx_path"] is not None
    assert os.path.exists(final_state["final_pptx_path"])
    assert final_state["is_approved"] is True
