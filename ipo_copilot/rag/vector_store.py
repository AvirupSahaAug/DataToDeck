"""
Local Vector Store & Citation Index for IPO Copilot
Provides 100% local dense & keyword retrieval over regulatory documents without external embedding APIs.
"""

import os
import json
import numpy as np
from typing import List, Dict, Any, Tuple, Optional
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from ipo_copilot.ingestion.schema import DocumentChunk

INDEX_PATH = "data/vector_store_index.json"


class LocalVectorStore:
    def __init__(self, index_path: str = INDEX_PATH):
        self.index_path = index_path
        self.chunks: List[DocumentChunk] = []
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", max_features=10000)
        self.matrix = None
        self._load_index()

    def _load_index(self):
        """Loads chunks from persistent JSON file if it exists."""
        if os.path.exists(self.index_path):
            try:
                with open(self.index_path, "r", encoding="utf-8") as f:
                    raw_data = json.load(f)
                    self.chunks = [DocumentChunk(**item) for item in raw_data]
                if self.chunks:
                    texts = [c.content for c in self.chunks]
                    self.matrix = self.vectorizer.fit_transform(texts)
            except Exception as e:
                print(f"[VectorStore] Failed to load index: {e}")

    def save_index(self):
        """Persists indexed chunks to JSON."""
        os.makedirs(os.path.dirname(os.path.abspath(self.index_path)), exist_ok=True)
        data = [c.model_dump() for c in self.chunks]
        with open(self.index_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def add_chunks(self, new_chunks: List[DocumentChunk]) -> int:
        """Adds and indexes new document chunks."""
        existing_ids = {c.chunk_id for c in self.chunks}
        to_add = [c for c in new_chunks if c.chunk_id not in existing_ids]

        if not to_add:
            return 0

        self.chunks.extend(to_add)
        texts = [c.content for c in self.chunks]
        self.matrix = self.vectorizer.fit_transform(texts)
        self.save_index()
        return len(to_add)

    def retrieve(self, query: str, top_k: int = 4) -> List[Dict[str, Any]]:
        """
        Retrieves top_k relevant document chunks with relevance score and exact citation metadata.
        """
        if not self.chunks or self.matrix is None:
            return []

        query_vec = self.vectorizer.transform([query])
        similarities = cosine_similarity(query_vec, self.matrix).flatten()

        top_indices = np.argsort(similarities)[::-1][:top_k]
        results = []

        for idx in top_indices:
            score = float(similarities[idx])
            chunk = self.chunks[idx]
            citation_str = f"[{chunk.source_doc} | Page {chunk.page_number} | Section: '{chunk.section_title}']"
            
            results.append({
                "chunk_id": chunk.chunk_id,
                "source_doc": chunk.source_doc,
                "page_number": chunk.page_number,
                "section_title": chunk.section_title,
                "content": chunk.content,
                "score": round(score, 4),
                "citation": citation_str,
                "chunk_type": chunk.chunk_type
            })

        return results


# Global singleton instance
_default_store: Optional[LocalVectorStore] = None

def get_vector_store() -> LocalVectorStore:
    global _default_store
    if _default_store is None:
        _default_store = LocalVectorStore()
    return _default_store
