"""
Integration tests for FastAPI endpoints.
"""

import pytest
from fastapi.testclient import TestClient
from ipo_copilot.api.app import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["database_records"] > 0


def test_reconcile_endpoint():
    response = client.get("/api/reconcile")
    assert response.status_code == 200
    data = response.json()
    assert data["total_items_scanned"] > 0
    assert data["flagged_discrepancies"] >= 1


def test_query_endpoint():
    payload = {
        "query": "What are the Top 3 customer concentration risks disclosed in the DRHP?",
        "entity_name": "Acme Corp"
    }
    response = client.post("/api/query", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert len(data["citations"]) > 0
