# 📊 DataToDeck
### Agentic Financial Document Intelligence, Model Auditing & Decision Deck Engine
*Built with LangGraph, PyMuPDF, DuckDB / SQLite, Local Vector RAG, FastMCP, and Automated Critic Guardrails.*

---

## 🌟 Overview

**DataToDeck** is an enterprise-grade agentic financial document intelligence, auditing, and decision deck system built for investment bankers, private equity analysts, and institutional investors.

It ingests multi-sheet financial models (`.xlsx`), regulatory prospectuses (`.pdf` / DRHP / 10-K), and tabular data (`.csv`), reconciles conflicting numbers across documents, performs layout-aware RAG with exact page citations, executes NL-to-SQL over normalized financial metrics, enriches analysis with live market comps & SEC EDGAR filings, gates unverified outputs behind an automated Critic/Guardrail evaluation layer, and generates 16:9 executive presentation decks (`.pptx`).

---

## 🏗️ Architecture & Multi-Node Workflow

```mermaid
flowchart TD
    UserQuery["Analyst Query / Dataset / Filings"] --> Planner["Planner & Router Node<br/>(Intent Dispatch & Roadmap Plan)"]

    subgraph LangGraph Multi-Agent Orchestration
        Planner -->|Factual Disclosures / Litigation| RAGNode["PDF / RAG Node<br/>(PyMuPDF + Exact Page Citations)"]
        Planner -->|Financial Metrics / Cap Table| SQLNode["SQL Analyst Node<br/>(DuckDB / SQLite NL-to-SQL)"]
        Planner -->|Cross-Document Audit| ReconcileNode["Reconciliation Node<br/>(Spreadsheet-to-PDF Variance & Discrepancy Matrix)"]
        Planner -->|Peer Multiples / SEC Filings| LiveNode["Live Data Node<br/>(yfinance Comps + SEC EDGAR + RSS News)"]
        Planner -->|Deck Synthesis / Visuals| CodeNode["Code Executor Node<br/>(Python Data Science Sandbox)"]

        CodeNode --> PresentationNode["Presentation Node<br/>(16:9 PPTX Builder)"]

        RAGNode & SQLNode & ReconcileNode & LiveNode & PresentationNode --> CriticNode["Critic & Guardrail Node<br/>(Source Traceability, RAGAS Scoring & Review Barrier)"]

        CriticNode -->|Approved & High Confidence| ValidatedOutput["Validated Intelligence / Executive Deck"]
        CriticNode -->|Discrepancy / Out-of-Scope| ReviewOutput["⚠️ Flagged for Human Review + Discrepancy Alert"]
    end

    subgraph Ingestion & Knowledge Base
        SpreadsheetDoc[".xlsx Spreadsheets"] --> SheetParser["Multi-Sheet OpenPyXL Parser"]
        PDFDoc[".pdf Filings / DRHP"] --> PDFParser["Layout-Aware PyMuPDF Extractor"]
        SheetParser & PDFParser --> SQLiteDB[("SQLite Financial Metrics DB<br/>(Normalized Schema)")]
        PDFParser --> LocalVectorDB[("Local Vector Store<br/>(Chunk & Page Citation Index)")]
    end
```

---

## 🛠️ Unified FastMCP Tool Layer (`mcp_servers/server.py`)

All core functionalities are exposed as standardized Model Context Protocol (MCP) tools for Claude Desktop, Cursor, or MCP clients:

| Category | FastMCP Tool | Description |
| :--- | :--- | :--- |
| **Data & SQL** | `inspect_dataset_schema(path)` | Inspects CSV, Parquet, or SQLite schema, row counts, and sample values |
| | `execute_sql_query(query, path)` | Executes DuckDB / SQLite query on normalized metrics or raw data |
| **Sandbox & Deck** | `execute_python_sandbox(code, path)` | Runs Python code and saves publication-ready visual figures |
| | `generate_pptx_deck(spec, path)` | Generates 16:9 PowerPoint presentation deck from JSON spec |
| **PDF & RAG** | `parse_pdf_document(pdf_path)` | Ingests PDF filings with layout awareness (tables, headings, footnotes) |
| | `retrieve_relevant_chunks(query, k)` | Retrieves top chunks with exact document and page number citations |
| **Reconciliation** | `reconcile_financial_metrics(tol)` | Cross-checks spreadsheet vs PDF metrics: `{metric, spreadsheet_val, pdf_val, match, source_refs}` |
| **Live Telemetry** | `web_search(query)` | Live DuckDuckGo web and market search |
| | `get_market_data(ticker)` | Live EV/Revenue, P/E, and Market Cap multiples via yfinance |
| | `get_filings(company)` | Fetches recent 10-K, 10-Q, 8-K filings from free public SEC EDGAR API |
| | `get_news(query)` | Aggregates recent financial news via RSS / Web |

---

## 📂 Repository Layout

```
DataToDeck/
├── agent/
│   ├── graph.py               # LangGraph StateGraph with Planner, RAG, SQL, Live, Reconcile & Critic
│   ├── llm.py                 # Local LLM wrapper (Ollama / Gemini / Fallback)
│   ├── mcp_client.py          # MCP tool client bindings
│   ├── state.py               # Unified AgentState TypedDict schema
│   └── nodes/
│       ├── planner.py         # Roadmap planner & multi-intent router
│       ├── pdf_rag.py         # RAG retrieval with exact page citations
│       ├── sql_analyst.py     # NL-to-SQL over normalized financial metrics & raw datasets
│       ├── code_executor.py   # Python sandbox & visual chart generation
│       ├── presentation.py    # PPTX deck specification generator
│       ├── reconciliation.py  # Spreadsheet-to-PDF variance auditor
│       ├── live_data.py       # Live market comps, SEC EDGAR, and RSS news
│       └── critic.py          # Extended guardrail & RAGAS evaluation node
├── mcp_servers/
│   ├── pptx_engine.py         # 16:9 PowerPoint builder (KPI dashboards, charts, tables)
│   └── server.py              # Unified FastMCP server exposing all 11 MCP tools
├── ipo_copilot/               # Ingestion, RAG vector store, and live API modules
├── data/
│   ├── sample_acme_ipo_model.xlsx # Multi-tab financial model (Cap table, P&L, Balance Sheet)
│   ├── sample_acme_drhp_prospectus.pdf # Multi-page DRHP filing with intentional variance
│   ├── saas_metrics.csv       # Raw tabular dataset for analytics
│   └── eval_qa_dataset.json   # 10 curated evaluation benchmark test cases
├── tests/
│   ├── test_ingestion.py      # Spreadsheet & PDF parsing tests
│   ├── test_reconciliation.py # Cross-document discrepancy tests
│   ├── test_guardrails.py     # Critic guardrail gating tests
│   ├── test_pipeline.py       # End-to-end dataset & PPTX deck generation tests
│   └── test_api.py            # FastAPI REST integration tests
├── output/                    # Generated presentation decks and chart figures
├── run_server.py              # FastAPI server runner (http://localhost:8000)
├── run_eval.py                # Automated benchmark evaluation runner
├── main.py                    # Interactive CLI runner
└── README.md                  # Documentation
```

---

## 🚀 Quickstart & Interactive Commands

### 1. Ingest Documents
Ingest spreadsheet financial models and regulatory prospectuses into SQLite and the local Vector Store:
```bash
../.venv/bin/python3 main.py ingest data/sample_acme_ipo_model.xlsx data/sample_acme_drhp_prospectus.pdf
```

---

### 2. Run Cross-Document Reconciliation Audit
Cross-references metrics between the spreadsheet model and DRHP PDF filing:
```bash
../.venv/bin/python3 main.py reconcile
```
*Output detects that FY23 EBITDA in Excel (\$14.2M) exceeds DRHP (\$13.5M) by 5.19% due to acquisition adjustments.*

---

### 3. Query Scenarios with Traceable Citations

#### 🔍 Qualitative Risk Factors & Litigation (PDF RAG):
```bash
../.venv/bin/python3 main.py query "What pending litigation and customer concentration risks are disclosed in the DRHP?"
```

#### 📊 Cap Table Ownership & Dilution:
```bash
../.venv/bin/python3 main.py query "What is the fully diluted share count and Founder equity ownership percentage in the cap table?"
```

#### 🔢 NL-to-SQL over Normalized Financial Metrics:
```bash
../.venv/bin/python3 main.py query "What was the Total Revenue in FY22 vs FY23 vs FY24?"
```

#### 📈 Live Market Valuation Multiples:
```bash
../.venv/bin/python3 main.py query "What are the live trading EV/Revenue and P/E valuation multiples for CRM, NOW, and SNOW?"
```

#### 📋 Public SEC EDGAR Filings:
```bash
../.venv/bin/python3 main.py query "Fetch recent SEC EDGAR 10-K filings for AAPL"
```

#### 🛡️ Guardrail Barrier on Unanswerable / Future Speculation Queries:
```bash
../.venv/bin/python3 main.py query "What will Acme Corp's net income be in 2045?"
```
*Output gates the out-of-scope question with a `⚠️ GUARDRAIL ALERT — FLAGGED FOR HUMAN REVIEW` banner.*

---

### 4. Run Automated Evaluation Benchmark (100% Passing)
```bash
PYTHONPATH=. ../.venv/bin/python3 run_eval.py
```

---

### 5. Run Pytest Test Suite (12 / 12 Passing)
```bash
PYTHONPATH=. ../.venv/bin/python3 -m pytest tests/ -v
```

---

### 6. Launch FastAPI REST Server
```bash
../.venv/bin/python3 run_server.py
```
*Interactive Swagger API documentation available at `http://localhost:8000/docs`.*
