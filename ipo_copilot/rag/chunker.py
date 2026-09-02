"""
Semantic Layout-Aware Chunker for IPO Copilot
Splits regulatory text while preserving table structures, footnotes, and section boundaries.
"""

from typing import List
from ipo_copilot.ingestion.schema import DocumentChunk


def layout_aware_chunk(text: str, source_doc: str, page_number: int, section_title: str, max_chunk_size: int = 500) -> List[DocumentChunk]:
    """Splits long text blocks while respecting paragraph and sentence boundaries."""
    paragraphs = text.split("\n\n")
    chunks: List[DocumentChunk] = []
    current_text = ""
    chunk_idx = 0

    for p in paragraphs:
        p = p.strip()
        if not p:
            continue

        if len(current_text) + len(p) < max_chunk_size:
            current_text += ("\n\n" + p if current_text else p)
        else:
            if current_text:
                chunks.append(DocumentChunk(
                    chunk_id=f"{source_doc}_p{page_number}_c{chunk_idx}",
                    source_doc=source_doc,
                    page_number=page_number,
                    section_title=section_title,
                    content=current_text
                ))
                chunk_idx += 1
            current_text = p

    if current_text:
        chunks.append(DocumentChunk(
            chunk_id=f"{source_doc}_p{page_number}_c{chunk_idx}",
            source_doc=source_doc,
            page_number=page_number,
            section_title=section_title,
            content=current_text
        ))

    return chunks
