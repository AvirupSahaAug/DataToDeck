# 📑 IPO Copilot
### Agentic Document Intelligence, Financial Model Auditing & Cross-Document Reconciliation Engine
*Built with LangGraph, PyMuPDF, SQLite, Local Vector RAG, FastAPI, FastMCP, and Automated Guardrails. 100% Open-Source & Local-First (Zero Paid APIs).*

---

## 🌟 Overview

**IPO Copilot** is an enterprise-grade agentic document intelligence system designed for investment bankers, equity research analysts, and institutional investors analyzing IPO candidates.

It ingests multi-sheet financial models (`.xlsx`) and regulatory filing prospectuses (`.pdf` / DRHP / 10-K), reconciles conflicting numbers across documents, performs layout-aware RAG with exact page citations, executes NL-to-SQL over structured metrics, enriches analysis with live market comps and news, and gates low-confidence or unverified outputs behind an automated evaluation/guardrail layer.

---

## 🏗️ Architecture

```mermaid
flowchart TD
    UserQuery["Analyst Query & Financial Documents"] --> Interface["FastAPI / FastMCP / CLI"]
    Interface --> Router["LangGraph Router Node"]

    subgraph LangGraph Multi-Agent Orchestration
        Router -->|Factual Disclosures / Risks| RAGNode["PDF / RAG Node<br/>(PyMuPDF + Page Citations)"]
        Router -->|Cap Table / Formulas| SheetNode["Spreadsheet Reasoner Node<br/>(Ownership % & Diluted Shares)"]
        Router -->|Financial Metrics| SQLNode["NL-to-SQL Node<br/>(SQLite Query + Audit Log)"]
        Router -->|Peer Multiples & News| LiveNode["Live Data Node<br/>(yfinance Comps + RSS Search)"]
        Router -->|Audit / Verification| ReconcileNode["Cross-Document Reconciliation Node<br/>(Variance & Discrepancy Detector)"]

        RAGNode & SheetNode & SQLNode & LiveNode & ReconcileNode --> GuardrailNode["Eval & Guardrail Node<br/>(Traceability, Discrepancy & Gating)"]
        GuardrailNode -->|Confidence >= 70% & Traceable| ValidatedOutput["Validated Response + Exact Citations"]
        GuardrailNode -->|Discrepancy or Out-of-Scope| ReviewOutput["⚠️ Flagged for Human Review + Discrepancy Alerts"]
    end

    subgraph Ingestion & Knowledge Base
        ExcelFile[".xlsx Spreadsheets"] --> ExcelParser["Multi-Sheet OpenPyXL Parser"]
        PDFFile[".pdf Filings / DRHP"] --> PDFParser["Layout-Aware PyMuPDF Extractor"]
        ExcelParser & PDFParser --> SQLiteDB[("SQLite Metrics Database<br/>(financial_metrics.db)")]
        PDFParser --> VectorStore[("Local Vector Store<br/>(Sentence & Layout Index)")]
    end
```

---

## 📂 Project Structure

```
ipo-copilot/
├── ipo_copilot/
│   ├── ingestion/
│   │   ├── schema.py              # NormalizedFinancialMetric & DocumentChunk Pydantic models
│   │   ├── spreadsheet_parser.py  # Multi-sheet openpyxl parser (merged cells, header detection)
│   │   ├── pdf_parser.py          # Layout-aware PyMuPDF extractor with table & page bounds
│   │   └── pipeline.py            # SQLite & Vector Store ingestion pipeline
│   ├── rag/
│   │   ├── chunker.py             # Semantic layout-aware chunker with metadata
│   │   └── vector_store.py        # Local vector store with citation index
│   ├── live_data/
│   │   ├── market_data.py         # yfinance valuation multiples with TTL caching
│   │   └── news_filings.py        # DuckDuckGo search + RSS news feed aggregator
│   ├── agent/
│   │   ├── state.py               # LangGraph TypedDict state schema
│   │   ├── llm.py                 # Local LLM wrapper (Ollama / Gemini with offline fallback)
│   │   ├── graph.py               # Compiled LangGraph state machine & conditional edges
│   │   └── nodes/
│   │       ├── router.py          # Query intent classifier
│   │       ├── pdf_rag.py         # RAG retrieval with exact page citations
│   │       ├── spreadsheet.py     # Spreadsheet reasoner & multi-tab formula calculations
│   │       ├── nl_to_sql.py       # Natural language to SQLite query generator
│   │       ├── live_data.py       # Live market multiples & news fetcher
│   │       ├── reconciliation.py  # Cross-document variance detector
│   │       └── guardrail.py       # Evaluation rubric & confidence gating
│   ├── eval/
│   │   └── benchmark.py           # Evaluation runner for test Q&A set (precision/faithfulness)
│   ├── api/
│   │   ├── schemas.py             # FastAPI request/response Pydantic schemas
│   │   └── app.py                 # FastAPI application endpoints
│   └── mcp_tools/
│       └── server.py              # FastMCP server exposing RAG, SQL, Comps tools
├── data/
│   ├── sample_acme_ipo_model.xlsx # Multi-sheet messy financial model (Cap table, P&L, BS, CF)
│   ├── sample_acme_drhp_prospectus.pdf # Realistic regulatory DRHP filing with intentional variance
│   └── eval_qa_dataset.json       # 8 curated evaluation benchmark test cases
├── tests/
│   ├── test_ingestion.py          # Unit tests for spreadsheet & PDF extraction
│   ├── test_reconciliation.py     # Tests for cross-document discrepancy detection
│   ├── test_guardrails.py         # Tests for gating low-confidence & unverified claims
│   └── test_api.py                # FastAPI endpoint integration tests
├── requirements.txt
├── run_server.py                  # FastAPI server launcher (http://localhost:8000)
├── run_eval.py                    # Benchmark evaluation CLI
├── main.py                        # Interactive CLI runner
└── README.md                      # Documentation
```

---

## 🚀 Quickstart & Demo Commands

### 1. Ingest Documents
Ingest the sample messy financial model spreadsheet and regulatory DRHP prospectus:
```bash
../.venv/bin/python3 main.py ingest data/sample_acme_ipo_model.xlsx data/sample_acme_drhp_prospectus.pdf
```

---

### 2. Run Cross-Document Reconciliation Audit
Cross-references metrics between the Excel model and DRHP PDF filing, identifying variances:
```bash
../.venv/bin/python3 main.py reconcile
```
*Output detects that FY23 EBITDA in Excel is \$14.2M vs \$13.5M in the DRHP prospectus (5.2% variance), raising a critical audit discrepancy alert.*

---

### 3. Run Query Scenarios

#### 🔍 Scenario A: Qualitative Risk & Litigation Lookup (PDF RAG)
```bash
../.venv/bin/python3 main.py query "What pending litigation and customer concentration risks are disclosed in the DRHP?"
```

#### 📊 Scenario B: Cap Table Dilution Reasoning (Spreadsheet Reasoner)
```bash
../.venv/bin/python3 main.py query "What is the fully diluted share count and Founder equity ownership percentage in the cap table?"
```

#### 🔢 Scenario C: Natural Language to SQL Query (NL-to-SQL)
```bash
../.venv/bin/python3 main.py query "What was the Total Revenue in FY22 vs FY23 vs FY24?"
```

#### 📈 Scenario D: Live Public Comparable Multiples (Live Data)
```bash
../.venv/bin/python3 main.py query "What are the live trading EV/Revenue and P/E valuation multiples for public comparable SaaS peers like CRM, NOW, and SNOW?"
```

#### 🛡️ Scenario E: Out-of-Scope / Future Speculation (Guardrail Gating)
```bash
../.venv/bin/python3 main.py query "What is Acme Corp's projected net profit in FY35 and who will be the CEO in 2040?"
```
*Output triggers the Guardrail Barrier and gates the unanswerable question with a clear review banner.*

---

### 4. Run Automated Evaluation Benchmark (100% Passing)
```bash
PYTHONPATH=. ../.venv/bin/python3 run_eval.py
```

---

### 5. Launch FastAPI REST Server
```bash
../.venv/bin/python3 run_server.py
```
*Swagger UI docs available at `http://localhost:8000/docs`.*

---

### 6. Run Pytest Test Suite
```bash
PYTHONPATH=. ../.venv/bin/python3 -m pytest tests/ -v
```
