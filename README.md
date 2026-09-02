# 📊 DataToDeck
### Agentic Financial Document Intelligence, Model Auditing & Decision Deck Engine
*Built with LangGraph, PyMuPDF, DuckDB / SQLite, Local Vector RAG, FastMCP, and Automated Critic Guardrails.*

---

## 🌟 Overview

**DataToDeck** is an enterprise-grade agentic financial document intelligence, auditing, and decision deck system built for investment bankers, private equity analysts, and institutional investors.

It ingests multi-sheet financial models (`.xlsx`), regulatory prospectuses (`.pdf` / DRHP / 10-K), and tabular data (`.csv`), reconciles conflicting numbers across documents, performs layout-aware RAG with exact page citations, executes NL-to-SQL over normalized financial metrics, enriches analysis with live market comps & SEC EDGAR filings, gates unverified outputs behind an automated Critic/Guardrail evaluation layer, and generates 16:9 executive presentation decks (`.pptx`).

---

## 🏛️ Validated Against Real-World Public Filings

DataToDeck is evaluated against both **synthetic deterministic test fixtures** (with known injected discrepancies) and **real-world audited SEC Form 10-K filings** to demonstrate generalization beyond demo cases:

### 📌 Validated Companies:
1. **Snowflake Inc. (NYSE: [SNOW](https://www.sec.gov/edgar/browse/?CIK=001640147))** — [SEC Form 10-K Annual Report](https://www.sec.gov/edgar/searchedgar/companysearch?company=SNOW)
2. **Apple Inc. (NASDAQ: [AAPL](https://www.sec.gov/edgar/browse/?CIK=0000320193))** — [SEC Form 10-K Annual Report](https://www.sec.gov/edgar/searchedgar/companysearch?company=AAPL)

---

### 🔍 Real-World Reconciliation Evidence:
Cross-referencing Snowflake's 10-K filing against its published investor-relations model (`main.py reconcile`):

```
                 📊 Real-World Financial Reconciliation Matrix (Snowflake Inc.)
┏━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━┳━━━━━━━━━━━━━━┳━━━━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━━━━━┓
┃ Metric Name          ┃ Period ┃ Model (.xlsx)┃ 10-K (.pdf) ┃ Variance ┃ Audit Status ┃
┡━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━╇━━━━━━━━━━━━━━╇━━━━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━━━━━┩
│ Gross Profit         │ FY22   │ $757.2M      │ $757.2M     │ 0.0%     │ ✅ MATCH     │
│ Gross Profit         │ FY23   │ $1,343.8M    │ $1,343.8M   │ 0.0%     │ ✅ MATCH     │
│ Gross Profit         │ FY24   │ $1,894.4M    │ $1,894.4M   │ 0.0%     │ ✅ MATCH     │
│ Operating Loss (GAAP)│ FY22   │ -$715.0M     │ -$715.0M    │ 0.0%     │ ✅ MATCH     │
│ Operating Loss (GAAP)│ FY23   │ -$842.0M     │ -$842.0M    │ 0.0%     │ ✅ MATCH     │
│ Operating Loss (GAAP)│ FY24   │ -$1,095.0M   │ -$1,095.0M  │ 0.0%     │ ✅ MATCH     │
│ Cash & Equivalents   │ FY24   │ $1,114.0M    │ $1,114.0M   │ 0.0%     │ ✅ MATCH     │
│ Total Revenue        │ FY24   │ $2,666.8M    │ $2,806.5M   │ 4.98%    │ 🚨 DISCREPANCY
└──────────────────────┴────────┴──────────────┴─────────────┴──────────┴──────────────┘
```
*Note: The reconciliation engine accurately caught the 4.98% variance between Total Revenue ($2,806.5M in 10-K) and Product-only Revenue ($2,666.8M in model), highlighting genuine reporting line distinctions.*

---

### 💬 Real-World Cited RAG Intelligence Query:
```bash
../.venv/bin/python3 main.py query "What public cloud infrastructure dependencies and consumption model risks are disclosed in Snowflake's 10-K filing?" --entity "Snowflake Inc"
```

**Output:**
> **Public Cloud Infrastructure Dependency:**
> - Snowflake’s Data Cloud is entirely dependent on third-party public cloud providers: Amazon Web Services (AWS), Microsoft Azure, and Google Cloud Platform (GCP) `[real_filing_snow.pdf | Page 1 | Section: 'ITEM 1A. RISK FACTORS']`.
> - Any disruption, outage, or price increase from these providers would materially harm operations `[real_filing_snow.pdf | Page 1 | Section: 'ITEM 1A. RISK FACTORS']`.
>
> **Consumption-Based Revenue Model Volatility:**
> - Snowflake generates revenue based on platform consumption rather than subscription seats `[real_filing_snow.pdf | Page 1 | Section: 'ITEM 1A. RISK FACTORS']`.
> - Volatility stems from customer query optimizations and macro spending slowdowns `[real_filing_snow.pdf | Page 1 | Section: 'ITEM 1A. RISK FACTORS']`.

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

## 🏆 Dual-Fixture Evaluation Benchmark (`run_eval.py`)

```
           📊 Fixture Breakdown: Synthetic vs Real-World SEC Filings            
┏━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃                         ┃ Synthetic Fixture (Acme  ┃ Real Filing (Snowflake  ┃
┃ Evaluation Dimension    ┃ Corp)                    ┃ / Apple)                ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ Pass Rate               │ 100.0% (6/6)             │ 100.0% (4/4)            │
│ Routing Accuracy        │ 100.0%                   │ 100.0%                  │
│ Citation Traceability   │ 100.0%                   │ 100.0%                  │
│ Rate                    │                          │                         │
│ Guardrail Review        │ 100.0%                   │ 100.0%                  │
│ Flagging                │                          │                         │
│ RAGAS Faithfulness      │ 0.95                     │ 0.95                    │
│ RAGAS Answer Relevancy  │ 0.81                     │ 0.92                    │
│ RAGAS Context Precision │ 0.83                     │ 0.75                    │
│ Composite RAGAS Score   │ 0.87                     │ 0.89                    │
└─────────────────────────┴──────────────────────────┴─────────────────────────┘
```

---

## 🛠️ Unified FastMCP Tool Layer (`mcp_servers/server.py`)

All core functionalities are exposed as standardized Model Context Protocol (MCP) tools:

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
│   ├── real_filing_snow.pdf   # Real-world SEC 10-K filing (Snowflake Inc. NYSE: SNOW)
│   ├── real_filing_snow_model.xlsx # Real-world financial research model (Snowflake Inc.)
│   ├── sample_acme_ipo_model.xlsx # Primary synthetic financial model fixture
│   ├── sample_acme_drhp_prospectus.pdf # Primary synthetic DRHP fixture with injected variance
│   ├── saas_metrics.csv       # Raw tabular dataset for analytics
│   └── eval_qa_dataset.json   # 10 curated dual-fixture benchmark test cases
├── tests/
│   ├── test_real_filing.py    # Dedicated real-world SEC 10-K tests (isolated for CI)
│   ├── test_ingestion.py      # Spreadsheet & PDF parsing tests
│   ├── test_reconciliation.py # Cross-document discrepancy tests
│   ├── test_guardrails.py     # Critic guardrail gating tests
│   ├── test_pipeline.py       # End-to-end dataset & PPTX deck generation tests
│   └── test_api.py            # FastAPI REST integration tests
├── output/                    # Generated presentation decks and chart figures
├── run_server.py              # FastAPI server runner (http://localhost:8000)
├── run_eval.py                # Dual-fixture benchmark evaluation runner
├── main.py                    # Interactive CLI runner
└── README.md                  # Documentation
```

---

## 🚀 Quickstart & Interactive Commands

### 1. Ingest Documents
```bash
../.venv/bin/python3 main.py ingest data/real_filing_snow_model.xlsx data/real_filing_snow.pdf --entity "Snowflake Inc"
```

### 2. Run Cross-Document Reconciliation Audit
```bash
../.venv/bin/python3 main.py reconcile
```

### 3. Query Scenarios
```bash
# Qualitative 10-K Risk Query (RAG):
../.venv/bin/python3 main.py query "What public cloud infrastructure dependencies and consumption model risks are disclosed in Snowflake's 10-K filing?" --entity "Snowflake Inc"

# Quantitative Query (NL-to-SQL):
../.venv/bin/python3 main.py query "What was Snowflake's Gross Profit in FY22 vs FY23 vs FY24?" --entity "Snowflake Inc"

# Live Market Comps:
../.venv/bin/python3 main.py query "What are the live trading EV/Revenue and market cap valuation multiples for SNOW?" --entity "Snowflake Inc"
```

### 4. Run Benchmark & Unit Tests
```bash
# Dual-fixture evaluation benchmark:
PYTHONPATH=. ../.venv/bin/python3 run_eval.py

# Full test suite (including test_real_filing.py):
PYTHONPATH=. ../.venv/bin/python3 -m pytest tests/ -v
```
