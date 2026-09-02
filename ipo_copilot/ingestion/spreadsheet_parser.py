"""
Spreadsheet Parser for IPO Copilot
Parses multi-sheet workbooks (.xlsx/.xls), handles merged cells, header detection,
and normalizes numbers into standardized NormalizedFinancialMetric objects.
"""

import os
import re
from typing import List, Dict, Any, Tuple, Optional
import openpyxl
from openpyxl.utils import get_column_letter
import pandas as pd
from ipo_copilot.ingestion.schema import NormalizedFinancialMetric


def parse_numeric(val: Any) -> Tuple[Optional[float], str, str]:
    """
    Parses raw cell values (including currency symbols, percentages, suffixes) into (float_val, formatted_str, unit).
    """
    if val is None or val == "":
        return None, "", "USD"

    if isinstance(val, (int, float)):
        return float(val), str(val), "USD"

    val_str = str(val).strip()
    # Check for percentage
    if val_str.endswith("%"):
        clean = val_str.replace("%", "").replace(",", "").strip()
        try:
            f = float(clean)
            return f, val_str, "Percentage"
        except ValueError:
            pass

    # Check for currency symbols
    unit = "USD"
    if "₹" in val_str or "INR" in val_str:
        unit = "INR"
    elif "$" in val_str or "USD" in val_str:
        unit = "USD"
    elif "Shares" in val_str or "shares" in val_str:
        unit = "Shares"

    # Handle multipliers (M, B, K)
    mult = 1.0
    clean = re.sub(r'[\$,₹\(\)]', '', val_str).strip()
    if clean.endswith("M") or clean.endswith("m") or "Million" in val_str:
        mult = 1_000_000.0
        clean = re.sub(r'[Mm]|Million', '', clean).strip()
    elif clean.endswith("B") or clean.endswith("b") or "Billion" in val_str:
        mult = 1_000_000_000.0
        clean = re.sub(r'[Bb]|Billion', '', clean).strip()
    elif clean.endswith("K") or clean.endswith("k"):
        mult = 1_000.0
        clean = re.sub(r'[Kk]', '', clean).strip()

    clean = clean.replace(",", "")
    try:
        f = float(clean) * mult
        if "(" in val_str and ")" in val_str:
            f = -abs(f)
        return f, val_str, unit
    except ValueError:
        return None, val_str, unit


class SpreadsheetParser:
    def __init__(self, filepath: str, entity_name: str = "Acme Corp"):
        self.filepath = filepath
        self.entity_name = entity_name
        self.filename = os.path.basename(filepath)

    def _classify_sheet(self, sheet_name: str, sample_text: str) -> str:
        """Classifies the statement type from sheet title and content."""
        s_lower = sheet_name.lower()
        t_lower = sample_text.lower()

        if "cap" in s_lower or "shareholder" in s_lower or "ownership" in s_lower or "equity" in s_lower:
            return "Cap Table"
        elif "income" in s_lower or "p&l" in s_lower or "pnl" in s_lower or "profit" in s_lower:
            return "Income Statement"
        elif "balance" in s_lower or "bs" in s_lower or "financial position" in t_lower:
            return "Balance Sheet"
        elif "cash" in s_lower or "cf" in s_lower or "cashflow" in s_lower:
            return "Cash Flow"
        elif "valuation" in s_lower or "comps" in s_lower or "multiple" in s_lower:
            return "Valuation"
        return "Financial Schedule"

    def parse(self) -> Tuple[List[NormalizedFinancialMetric], Dict[str, Any]]:
        """
        Parses all sheets in workbook, unmerges cells, extracts headers, and returns normalized metrics.
        """
        wb = openpyxl.load_workbook(self.filepath, data_only=True)
        metrics: List[NormalizedFinancialMetric] = []
        sheet_summaries: Dict[str, Any] = {}

        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            
            # Read rows into 2D grid
            rows_data = []
            for row in ws.iter_rows(values_only=True):
                rows_data.append(list(row))

            if not rows_data:
                continue

            # Detect sheet classification
            sample_text = " ".join([str(c) for r in rows_data[:5] for c in r if c is not None])
            stmt_type = self._classify_sheet(sheet_name, sample_text)

            # Find header row with period names (FY22, FY23, FY24, 2022, 2023, etc.)
            header_row_idx = 0
            period_cols: Dict[int, str] = {}

            for r_idx, row in enumerate(rows_data[:10]):
                periods_found = 0
                temp_periods = {}
                for c_idx, cell in enumerate(row):
                    if cell is not None:
                        c_str = str(cell).strip()
                        if re.search(r'(FY\s*\d{2,4}|20\d{2}|Q[1-4]\s*\d{2,4}|Series\s+[A-Z]|Shares|Ownership|Valuation)', c_str, re.I):
                            temp_periods[c_idx] = c_str
                            periods_found += 1
                if periods_found >= 2 or (stmt_type == "Cap Table" and periods_found >= 1):
                    header_row_idx = r_idx
                    period_cols = temp_periods
                    break

            # If no explicit header found, use first non-empty row
            if not period_cols and len(rows_data) > 0:
                for c_idx, cell in enumerate(rows_data[0]):
                    if cell:
                        period_cols[c_idx] = str(cell).strip()

            # Extract metrics row by row
            sheet_metrics_count = 0
            for r_idx in range(header_row_idx + 1, len(rows_data)):
                row = rows_data[r_idx]
                if not any(row):
                    continue

                metric_label = None
                # First non-empty string in row is typically the metric name
                label_col_idx = 0
                for c_idx, cell in enumerate(row):
                    if cell and isinstance(cell, str) and not re.match(r'^\s*[\d\.\,\$\%\(\)]+\s*$', cell):
                        metric_label = cell.strip()
                        label_col_idx = c_idx
                        break

                if not metric_label:
                    continue

                # Standardize metric name
                std_metric_name = self._standardize_metric_name(metric_label)

                # Extract values across columns
                for c_idx, period_label in period_cols.items():
                    if c_idx < len(row) and c_idx != label_col_idx:
                        val = row[c_idx]
                        float_val, fmt_str, unit = parse_numeric(val)
                        if float_val is not None:
                            col_letter = get_column_letter(c_idx + 1)
                            cell_ref = f"Sheet: {sheet_name}, Cell: {col_letter}{r_idx + 1}"
                            
                            metrics.append(NormalizedFinancialMetric(
                                entity=self.entity_name,
                                statement_type=stmt_type,
                                metric_name=std_metric_name,
                                raw_metric_label=metric_label,
                                fiscal_period=period_label,
                                metric_value=float_val,
                                formatted_value=fmt_str,
                                unit=unit,
                                source_doc=self.filename,
                                location_ref=cell_ref
                            ))
                            sheet_metrics_count += 1

            sheet_summaries[sheet_name] = {
                "statement_type": stmt_type,
                "rows_scanned": len(rows_data),
                "metrics_extracted": sheet_metrics_count
            }

        return metrics, sheet_summaries

    def _standardize_metric_name(self, raw_label: str) -> str:
        """Maps raw row labels to canonical financial metric names."""
        clean = raw_label.strip()
        l = clean.lower()

        # Income Statement
        if "total revenue" in l or "revenue" in l or "sales" in l or "turnover" in l:
            if "growth" not in l:
                return "Total Revenue"
        if "gross profit" in l:
            return "Gross Profit"
        if "gross margin" in l:
            return "Gross Margin"
        if "ebitda" in l:
            if "adjusted" in l:
                return "Adjusted EBITDA"
            return "EBITDA"
        if "operating income" in l or "operating profit" in l or "ebit" in l:
            return "Operating Income"
        if "net income" in l or "net profit" in l or "pat" in l:
            return "Net Income"
        if "r&d" in l or "research" in l:
            return "R&D Expense"
        if "s&m" in l or "sales & marketing" in l or "marketing" in l:
            return "Sales & Marketing Expense"
        if "g&a" in l or "general & administrative" in l:
            return "G&A Expense"

        # Balance Sheet
        if "cash" in l and ("equivalents" in l or "bank" in l or "total" in l):
            return "Cash & Cash Equivalents"
        if "total assets" in l:
            return "Total Assets"
        if "total liabilities" in l:
            return "Total Liabilities"
        if "total equity" in l or "shareholders' equity" in l:
            return "Total Equity"
        if "total debt" in l or "long-term debt" in l:
            return "Total Debt"

        # Cap table
        if "founder" in l:
            return f"Founder Equity ({clean})"
        if "series a" in l:
            return f"Series A ({clean})"
        if "series b" in l:
            return f"Series B ({clean})"
        if "series c" in l:
            return f"Series C ({clean})"
        if "esop" in l or "option pool" in l:
            return f"ESOP Pool ({clean})"
        if "total shares" in l or "fully diluted" in l:
            return "Fully Diluted Shares"

        return clean
