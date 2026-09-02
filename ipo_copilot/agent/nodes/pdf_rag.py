"""
PDF / RAG Node for IPO Copilot
Retrieves relevant regulatory document chunks and answers with strict source document + page citations.
"""

import json
from typing import Dict, Any, List
from ipo_copilot.agent.state import AgentState
from ipo_copilot.agent.llm import get_llm, extract_llm_text
from ipo_copilot.rag.vector_store import get_vector_store
from langchain_core.messages import SystemMessage, HumanMessage


def pdf_rag_node(state: AgentState) -> Dict[str, Any]:
    """Retrieves document chunks from vector store and generates cited answer."""
    query = state.get("query", "")
    vector_store = get_vector_store()

    chunks = vector_store.retrieve(query, top_k=4)
    citations = [c["citation"] for c in chunks]

    if not chunks:
        # Fallback if no indexed documents
        return {
            "retrieved_chunks": [],
            "citations": [],
            "draft_answer": f"No relevant regulatory filing documents found in the vector index for query: '{query}'. Please ingest the PDF filings first.",
            "confidence_score": 0.2
        }

    # Format context with explicit citation headers
    context_blocks = []
    for c in chunks:
        context_blocks.append(f"--- EXCERPT {c['citation']} ---\n{c['content']}\n")

    context_str = "\n".join(context_blocks)

    llm = get_llm()
    prompt = f"""
You are an expert IPO Due Diligence & Equity Research Analyst.
Answer the user's question using ONLY the provided regulatory filing excerpts.

CRITICAL INSTRUCTIONS:
1. Every factual statement must cite its exact source tag, e.g. [Document.pdf | Page X | Section: Y].
2. If the excerpts do not contain enough information to answer definitively, state what is missing rather than speculating.
3. Be precise with financial terminology, litigation risks, promoter shareholding, and regulatory disclosures.

Context Excerpts:
{context_str}

User Question: {query}
"""

    messages = [
        SystemMessage(content="You are a meticulous financial analyst. Always include exact source citations for all claims."),
        HumanMessage(content=prompt)
    ]

    try:
        resp = llm.invoke(messages)
        answer = extract_llm_text(resp).strip()
    except Exception as e:
        # Fallback direct snippet citation
        top_c = chunks[0]
        answer = f"According to regulatory filings: {top_c['content'][:300]}... {top_c['citation']}"

    return {
        "retrieved_chunks": chunks,
        "citations": citations,
        "draft_answer": answer,
        "confidence_score": 0.88 if len(chunks) >= 2 else 0.55
    }
