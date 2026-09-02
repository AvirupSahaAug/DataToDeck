"""
Data Schemas for IPO Copilot
Defines normalized financial metric records, document metadata, and reconciliation items.
"""

from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field


class NormalizedFinancialMetric(BaseModel):
    """Normalized structured financial metric across spreadsheets and filing documents."""
    entity: str = Field(..., description="Company name or entity (e.g. Acme Corp)")
    statement_type: str = Field(..., description="Statement type: Income Statement, Balance Sheet, Cash Flow, Cap Table, Valuation")
    metric_name: str = Field(..., description="Standardized metric name (e.g. Total Revenue, Gross Profit, Series B Shares)")
    raw_metric_label: str = Field(..., description="Original raw label in source document")
    fiscal_period: str = Field(..., description="Fiscal period (e.g. FY22, FY23, FY24, Q3-2024, Post-Series B)")
    metric_value: float = Field(..., description="Numeric value")
    formatted_value: str = Field(..., description="Formatted string with unit (e.g. $14.2M, 24.5%, 1,500,000 shares)")
    unit: str = Field(default="USD", description="Unit of measurement: USD, INR, Ratio, Percentage, Shares")
    source_doc: str = Field(..., description="Source filename (e.g. acme_ipo_model.xlsx or acme_drhp.pdf)")
    location_ref: str = Field(..., description="Exact location: 'Sheet: P&L, Cell: D14' or 'Page 42, Table 4.1'")
    notes: Optional[str] = Field(default=None, description="Footnotes or auditing comments")


class DocumentChunk(BaseModel):
    """Layout-aware chunk from PDF or financial document."""
    chunk_id: str
    source_doc: str
    page_number: int
    section_title: str
    content: str
    chunk_type: str = Field(default="text", description="text, table, or footnote")
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ReconciliationItem(BaseModel):
    """Cross-document reconciliation audit record."""
    metric_name: str
    fiscal_period: str
    spreadsheet_value: Optional[float] = None
    spreadsheet_ref: Optional[str] = None
    pdf_filing_value: Optional[float] = None
    pdf_filing_ref: Optional[str] = None
    variance_amount: float = 0.0
    variance_pct: float = 0.0
    status: str = Field(..., description="MATCH, DISCREPANCY, or UNILATERAL")
    notes: str = ""
