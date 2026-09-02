"""
Unit tests for cross-document reconciliation and discrepancy auditing.
"""

import pytest
from ipo_copilot.agent.nodes.reconciliation import cross_document_reconciliation


def test_cross_document_reconciliation():
    items = cross_document_reconciliation()
    assert len(items) > 0

    # Verify matching items
    matches = [i for i in items if i.status == "MATCH"]
    assert len(matches) >= 5

    # Verify intentional EBITDA discrepancy was caught!
    discrepancies = [i for i in items if i.status == "DISCREPANCY"]
    assert len(discrepancies) >= 1
    
    ebitda_disc = [d for d in discrepancies if "EBITDA" in d.metric_name and "FY23" in d.fiscal_period]
    assert len(ebitda_disc) == 1
    assert ebitda_disc[0].variance_pct > 3.0
