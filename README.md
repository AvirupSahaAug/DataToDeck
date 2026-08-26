# 📊 DataToDeck
### Autonomous Quantitative Data Analyst & Executive PowerPoint (`.pptx`) Engine
*A portfolio-grade autonomous multi-agent BI system powered by Model Context Protocol (MCP), LangGraph, Google Gemini (`gemini-3.1-flash-lite`), and `python-pptx`.*

---

## 🌟 Overview

**DataToDeck** bridges the gap between raw data and executive decision-making. Instead of manually inspecting CSVs, writing SQL queries, plotting charts in Jupyter Notebooks, and pasting screenshots into slides, **DataToDeck** orchestrates an autonomous multi-agent team that:
1. **Discovers & Profiles Dataset Schemas** via Model Context Protocol (MCP) tools.
2. **Generates & Runs DuckDB SQL Queries** on local data files with zero database configuration.
3. **Executes Sandboxed Python Visualizations** (Matplotlib & Seaborn) to generate 2 to 4+ publication-grade figures (300 DPI).
4. **Performs Qualitative & Technical Evaluations** (e.g. Wall Street Buy/Sell ratings, cohort retention diagnostics, growth drivers).
5. **Compiles Modern 16:9 Widescreen PowerPoint Presentations** (`.pptx`) embedding KPI cards, visual charts, data tables, and strategic recommendations.
6. **Iteratively Evaluates & Self-Refines Artifacts** via a LangGraph Critic loop.

---

## 🏗️ Architecture

```mermaid
flowchart TD
    UserQuery["User Analytical Query & CSV/Parquet Dataset"] --> Supervisor["LangGraph Planner / Supervisor Node"]

    subgraph LangGraph Multi-Agent Orchestration
        Supervisor --> Profiler["Data Profiler Node<br/>(Inspects Schema, Types & Nulls)"]
        Profiler --> SQLAnalyst["SQL Analyst Node<br/>(Generates & Runs DuckDB Queries)"]
        SQLAnalyst --> QuantCoder["Python Sandbox & Visualizer Node<br/>(Generates 2–4+ 300 DPI Charts)"]
        QuantCoder --> Storyteller["Executive Storyteller & Deck Architect<br/>(Synthesizes Narrative & KPI Cards)"]
        Storyteller --> PPTXBuilder["PPTX Presentation Compiler Node"]
        PPTXBuilder --> Critic["Critic & Quality Evaluator Gate"]
        Critic -->|Refinement Needed / Missing Files| QuantCoder
        Critic -->|Verified & Approved| FinalDeliverables["Final Artifacts: .pptx Deck + 300 DPI Charts"]
    end

    subgraph FastMCP Server Layer
        Profiler -.-> MCP1["inspect_dataset_schema"]
        SQLAnalyst -.-> MCP2["execute_sql_query"]
        QuantCoder -.-> MCP3["execute_python_sandbox"]
        PPTXBuilder -.-> MCP4["generate_pptx_deck"]
    end
```

---

## 📂 Project Structure

```
mcp/
├── mcp_servers/
│   ├── server.py              # FastMCP Server exposing schema inspection, SQL, sandbox & PPTX tools
│   └── pptx_engine.py         # 16:9 Widescreen python-pptx Layout & Theme Builder
├── agent/
│   ├── state.py               # LangGraph TypedDict state tracking
│   ├── llm.py                 # Gemini client (gemini-3.1-flash-lite) with offline fallback
│   ├── mcp_client.py          # MCP tool bindings for LangChain / LangGraph
│   ├── graph.py               # Multi-Agent StateGraph with cyclic critic loop
│   └── nodes/
│       ├── planner.py         # Strategic analysis planner
│       ├── sql_analyst.py     # Schema-aware DuckDB SQL query generator
│       ├── code_executor.py   # Multi-chart Python sandbox executor (Matplotlib/Seaborn)
│       ├── presentation.py    # Executive narrative architect & slide designer
│       └── critic.py          # Artifact validation & quality gate
├── data/
│   ├── apple_stock_market_real.csv # Real historical Apple AAPL stock price & volatility data
│   ├── netflix_titles_real.csv     # Real 7,787-title global Netflix catalog dataset
│   └── saas_metrics.csv            # 1,200-account enterprise B2B SaaS retention dataset
├── output/
│   ├── chart_1_overview.png   # Generated 300 DPI visual figures
│   ├── chart_2_breakdown.png
│   ├── chart_3_correlation.png
│   └── executive_analysis_presentation.pptx # Final styled PowerPoint Presentation
├── tests/
│   └── test_pipeline.py       # Pytest unit & integration test suite (100% passing)
├── .env.example               # GEMINI_API_KEY & GEMINI_MODEL configuration
├── requirements.txt           # Project dependencies
├── main.py                    # Rich-formatted interactive CLI runner
└── README.md                  # Comprehensive documentation
```

---

## 🚀 Quickstart & Setup

### 1. Environment Configuration
Copy the `.env.example` file and configure your Google Gemini API key:
```bash
cp .env.example .env
```
Inside `.env`:
```ini
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.1-flash-lite
```

### 2. Run Ready-Made Scenarios

#### 📈 Scenario 1: Apple (AAPL) Equity Technical & Momentum Review
*Computes 52-week spread, volume momentum, moving averages, Bollinger bands, technical Buy/Sell signal, and generates 3 distinct charts.*
```bash
../.venv/bin/python3 main.py \
  --dataset data/apple_stock_market_real.csv \
  --query "Perform an in-depth quantitative and technical equity analysis on Apple (AAPL). 1) Compute overall trading metrics: 52-week High/Low spread, average daily volume, and percentage of Increasing vs Decreasing days. 2) Generate 3 distinct charts: Chart 1: Price trend with 30-day moving average (mavg) and Bollinger bands (up/dn); Chart 2: Daily trading volume colored by Increasing vs Decreasing direction; Chart 3: Monthly price volatility distribution boxplot. 3) Provide an explicit Technical Signal Rating (Strong Buy / Buy / Hold / Underperform / Strong Sell) with target entry zones, key support/resistance levels, and stop-loss levels. 4) Build a comprehensive 6-slide Executive Investor Briefing presentation."
```

#### 🎬 Scenario 2: Netflix Global Content Acquisition Strategy
*Analyzes 7,787 verified titles, movie vs series expansion, top producing nations, and decade release velocity.*
```bash
../.venv/bin/python3 main.py \
  --dataset data/netflix_titles_real.csv \
  --query "Analyze the proportion of Movies vs TV Shows, top content producing countries (USA, India, UK), and yearly release trends from 2012 to 2021. Generate an executive content acquisition strategy deck."
```

#### 💼 Scenario 3: B2B SaaS Customer Churn & Retention Diagnostics
*Identifies churn triggers across subscription tiers, NPS brackets, and support ticket velocity.*
```bash
../.venv/bin/python3 main.py \
  --dataset data/saas_metrics.csv \
  --query "Analyze churn rate across Starter, Professional, and Enterprise tiers. Identify the correlation between 30-day support tickets, NPS score, and customer attrition. Build an executive retention playbook presentation."
```

#### 📁 Scenario 4: Analyze Any Custom CSV
```bash
../.venv/bin/python3 main.py \
  --dataset /path/to/your/custom_dataset.csv \
  --query "Analyze primary trends, compute key KPIs, plot 3 charts, and generate an executive board review deck."
```

---

## 📊 Presentation Engine Features (`python-pptx`)

The built-in slide engine generates **16:9 Widescreen presentations** with an executive design system:
- **Hero Title Slide**: Topic, subtitle, author, and date with dark slate & vibrant blue accent styling.
- **Executive Summary Slide**: Core quantitative takeaways with a highlighted strategic callout banner.
- **KPI Metrics Dashboard**: Modern card containers with bold numbers, labels, and trend badges (`+18.2% YoY`).
- **Multi-Chart Analytical Slides**: Dedicated slide per generated chart embedding 300 DPI figures with side-by-side key observations.
- **Strategic Recommendations**: Prioritized action cards labeled by business impact (High / Medium).

---

## 🛠️ Standalone FastMCP Server

You can also run the FastMCP server independently to connect it to Claude Desktop, Cursor, or any MCP client:

```bash
../.venv/bin/python3 -m mcp_servers.server
```

**Exposed MCP Tools**:
- `inspect_dataset_schema(dataset_path)`: Returns row counts, column types, null stats, cardinality, and sample rows.
- `execute_sql_query(query, dataset_path)`: Runs DuckDB SQL queries against table `data`.
- `execute_python_sandbox(code, output_chart_path)`: Executes Python code with Matplotlib/Seaborn/Pandas in an isolated environment.
- `generate_pptx_deck(deck_spec_json, output_path)`: Generates complete `.pptx` presentations from structured JSON schemas.

---

## 🧪 Automated Testing

Run the full pytest suite to verify all MCP tools, presentation builders, and LangGraph pipelines:

```bash
../.venv/bin/python3 -m pytest tests/test_pipeline.py -v
```
# DataToDeck
# DataToDeck
