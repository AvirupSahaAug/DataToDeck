"""
Planner Node: Analyzes dataset schema and generates a structured analytical roadmap.
"""

import json
from langchain_core.messages import SystemMessage, HumanMessage
from agent.state import AgentState
from agent.llm import get_llm, extract_text
from mcp_servers.server import inspect_dataset_schema


def planner_node(state: AgentState) -> dict:
    """Inspects dataset schema and constructs an analytical plan."""
    dataset_path = state.get("dataset_path", "data/saas_metrics.csv")
    user_query = state.get("user_query", "Perform data analysis")

    raw_schema = inspect_dataset_schema(dataset_path)
    schema_info = json.loads(raw_schema)

    llm = get_llm()

    prompt = f"""
You are an expert Chief Data Scientist.
User Goal: {user_query}
Dataset Path: '{dataset_path}'
Schema Summary:
{json.dumps(schema_info, indent=2)}

Develop a 4-step quantitative investigation plan specifically tailored to the dataset columns.
Return JSON with:
{{
  "plan_steps": ["step 1...", "step 2...", "step 3...", "step 4..."]
}}
"""

    messages = [
        SystemMessage(content="You are a data analytics planner. Respond ONLY with valid JSON."),
        HumanMessage(content=prompt)
    ]

    try:
        response = llm.invoke(messages)
        content = extract_text(response).strip()
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()
        
        parsed = json.loads(content)
        plan_steps = parsed.get("plan_steps", [])
    except Exception as e:
        plan_steps = [
            "Inspect primary metrics and column distributions",
            "Calculate key categorical aggregations and ratios",
            "Generate visual charts for top trends",
            "Synthesize strategic recommendations"
        ]

    return {
        "schema_info": schema_info,
        "analysis_plan": plan_steps,
        "iteration_count": state.get("iteration_count", 0) + 1
    }
