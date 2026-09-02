"""
PDF & Regulatory Filing Parser for IPO Copilot
Extracts layout-aware text, tables, section headers, footnotes, and financial metrics using PyMuPDF.
"""

import os
import re
from typing import List, Dict, Any, Tuple, Optional
import pymupdf
from ipo_copilot.ingestion.schema import NormalizedFinancialMetric, DocumentChunk
from ipo_copilot.ingestion.spreadsheet_parser import parse_numeric


class PDFParser:
    def __init__(self, filepath: str, entity_name: str = "Acme Corp"):
        self.filepath = filepath
        self.entity_name = entity_name
        self.filename = os.path.basename(filepath)

    def parse(self) -> Tuple[List[DocumentChunk], List[NormalizedFinancialMetric]]:
        """
        Extracts layout-aware document chunks and structured financial metrics from PDF.
        """
        doc = pymupdf.open(self.filepath)
        chunks: List[DocumentChunk] = []
        metrics: List[NormalizedFinancialMetric] = []

        current_section = "General Information"

        for page_num in range(len(doc)):
            page = doc[page_num]
            page_idx = page_num + 1
            text = page.get_text("text")

            # Extract sections / headers
            lines = [l.strip() for l in text.split("\n") if l.strip()]
            for line in lines[:5]:
                if re.match(r'^(SECTION|CHAPTER|ITEM|\bRISK FACTORS\b|\bFINANCIAL STATEMENTS\b|\bCAPITAL STRUCTURE\b|\bSUMMARY FINANCIAL INFORMATION\b)', line, re.I):
                    current_section = line
                    break

            # 1. Extract layout-aware Document Chunks (split by paragraph while keeping header context)
            paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
            if not paragraphs:
                paragraphs = [text]

            for p_idx, p_text in enumerate(paragraphs):
                if len(p_text) < 15:
                    continue

                chunk_type = "text"
                if "\t" in p_text or re.search(r'\b(in millions|Total Revenue|EBITDA|Net Income)\b', p_text, re.I):
                    chunk_type = "table"
                elif p_text.startswith("*") or p_text.startswith("Note:") or p_text.startswith("(1)"):
                    chunk_type = "footnote"

                chunk_id = f"{self.filename}_p{page_idx}_c{p_idx}"
                chunks.append(DocumentChunk(
                    chunk_id=chunk_id,
                    source_doc=self.filename,
                    page_number=page_idx,
                    section_title=current_section,
                    content=p_text,
                    chunk_type=chunk_type,
                    metadata={"line_count": len(p_text.splitlines())}
                ))

            # 2. Extract Text Tables from page text
            text_metrics = self._extract_metrics_from_text_lines(lines, page_idx, current_section)
            metrics.extend(text_metrics)

        doc.close()
        return chunks, metrics

    def _extract_metrics_from_text_lines(self, lines: List[str], page_num: int, section: str) -> List[NormalizedFinancialMetric]:
        """Parses tabular lines formatted with tabs or aligned columns."""
        metrics = []
        period_headers = []
        
        for line in lines:
            # Check for header with fiscal years
            if re.search(r'(FY\d{2,4}.*FY\d{2,4})', line):
                parts = [p.strip() for p in re.split(r'\t+|\s{2,}', line) if p.strip()]
                period_headers = [p for p in parts if re.match(r'^(FY\s*\d{2,4}|20\d{2}|Q[1-4])$', p, re.I)]
                continue

            if period_headers and ("$" in line or "M" in line or re.search(r'\d+\.\d+', line)):
                parts = [p.strip() for p in re.split(r'\t+|\s{2,}', line) if p.strip()]
                if len(parts) >= 2:
                    raw_label = parts[0]
                    values = parts[1:]
                    for c_idx, val_str in enumerate(values):
                        if c_idx < len(period_headers):
                            p_header = period_headers[c_idx]
                            f_val, fmt_str, unit = parse_numeric(val_str)
                            if f_val is not None:
                                metrics.append(NormalizedFinancialMetric(
                                    entity=self.entity_name,
                                    statement_type="Regulatory Filing Table",
                                    metric_name=self._standardize_label(raw_label),
                                    raw_metric_label=raw_label,
                                    fiscal_period=p_header,
                                    metric_value=f_val,
                                    formatted_value=fmt_str,
                                    unit=unit,
                                    source_doc=self.filename,
                                    location_ref=f"Page {page_num}, Table (Row: '{raw_label}')",
                                    notes=f"Section: {section}"
                                ))

        return metrics

    def _standardize_label(self, raw: str) -> str:
        r = raw.lower()
        if "revenue" in r:
            return "Total Revenue"
        if "gross profit" in r:
            return "Gross Profit"
        if "ebitda" in r:
            return "EBITDA"
        if "net income" in r:
            return "Net Income"
        if "cash" in r:
            return "Cash & Cash Equivalents"
        return raw.strip()
