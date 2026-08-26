"""
Code Executor Node: Generates and executes Python plotting code tailored to the actual dataset.
Supports dynamic generation of multiple charts (2, 3, 4+ plots) based on query complexity.
"""

import os
import json
import glob
from langchain_core.messages import SystemMessage, HumanMessage
from agent.state import AgentState
from agent.llm import get_llm, extract_text
from mcp_servers.server import execute_python_sandbox


def code_executor_node(state: AgentState) -> dict:
    """Generates and executes Python charting scripts via MCP sandbox."""
    dataset_path = state.get("dataset_path", "data/saas_metrics.csv")
    schema_info = state.get("schema_info", {})
    sql_queries = state.get("sql_queries", [])
    user_query = state.get("user_query", "")

    columns_list = [c["name"] for c in schema_info.get("columns", [])]
    llm = get_llm()

    # Clear old chart files before generating new ones
    for old_chart in glob.glob("output/chart_*.png"):
        try:
            os.remove(old_chart)
        except Exception:
            pass

    prompt = f"""
You are a Lead Data Visualization Engineer using Python (matplotlib, seaborn, pandas).
Dataset Path: '{dataset_path}'
Columns in dataset: {columns_list}
SQL Insights:
{json.dumps(sql_queries, indent=2)}

User Goal: {user_query}

Write Python code to generate 2 to 4 distinct, beautiful publication-grade visual charts:
- 'output/chart_1_overview.png' (e.g. Primary macro trend, price history, or distribution)
- 'output/chart_2_breakdown.png' (e.g. Categorical comparison, segment breakdown, or volume)
- 'output/chart_3_correlation.png' (e.g. Correlation heatmap, scatter plot, or risk indicator)
- 'output/chart_4_deepdive.png' (optional: Additional cohort, moving average, or deep-dive metric)

Requirements:
- Read '{dataset_path}' using pd.read_csv('{dataset_path}').
- Use modern theme: `sns.set_theme(style='whitegrid')`.
- Ensure each chart figure is properly configured with titles, axis labels, legends, and high resolution (dpi=300, bbox_inches='tight').
- Make sure plt.close('all') or plt.clf() is called between plots.

Respond ONLY with valid Python code inside a single ```python block.
"""

    messages = [
        SystemMessage(content="You are a data visualization expert. Return ONLY executable Python code."),
        HumanMessage(content=prompt)
    ]

    generated_charts = []
    error_logs = list(state.get("error_logs", []))

    try:
        response = llm.invoke(messages)
        code_content = extract_text(response).strip()
        if "```python" in code_content:
            code_content = code_content.split("```python")[1].split("```")[0].strip()
        elif "```" in code_content:
            code_content = code_content.split("```")[1].split("```")[0].strip()

        sandbox_res = execute_python_sandbox(code_content)
        parsed_res = json.loads(sandbox_res)

        if parsed_res.get("status") == "error":
            error_logs.append(f"Python Sandbox Error: {parsed_res.get('error_message')}")
    except Exception as e:
        error_logs.append(f"Code generation failed: {str(e)}")

    # Detect all newly generated chart images in output directory
    created_charts = sorted(glob.glob("output/chart_*.png"))
    for chart_file in created_charts:
        name_clean = os.path.basename(chart_file).replace("chart_", "").replace(".png", "").replace("_", " ").title()
        generated_charts.append({
            "chart_name": os.path.basename(chart_file),
            "path": chart_file,
            "summary": name_clean
        })

    return {
        "generated_charts": generated_charts,
        "error_logs": error_logs
    }
