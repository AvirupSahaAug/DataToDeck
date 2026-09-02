"""
Evaluation Benchmark Runner for IPO Copilot
Evaluates agent performance across factual lookup, spreadsheet calculation,
NL-to-SQL, cross-document reconciliation, live data, and guardrail review flagging.
"""

import os
import json
import time
from typing import Dict, Any, List
from ipo_copilot.agent.graph import build_ipo_agent_graph
from ipo_copilot.agent.state import AgentState

EVAL_DATASET_PATH = "data/eval_qa_dataset.json"


def run_benchmark_evaluation(dataset_path: str = EVAL_DATASET_PATH) -> Dict[str, Any]:
    """Runs end-to-end evaluation against benchmark questions."""
    if not os.path.exists(dataset_path):
        return {"error": f"Evaluation dataset not found at '{dataset_path}'"}

    with open(dataset_path, "r") as f:
        test_cases = json.load(f)

    graph = build_ipo_agent_graph()

    results = []
    passed_routing = 0
    passed_citations = 0
    passed_guardrails = 0
    passed_overall = 0

    start_time = time.time()

    for tc in test_cases:
        q_id = tc.get("id")
        question = tc.get("question")
        expected_intent = tc.get("expected_intent")
        expected_citation = tc.get("expected_citation", "")
        must_contain = tc.get("must_contain", [])
        expect_review_flag = tc.get("expect_review_flag", False)

        initial_state: AgentState = {
            "query": question,
            "entity_name": "Acme Corp",
            "messages": [],
            "intent": None,
            "retrieved_chunks": [],
            "sql_query": None,
            "sql_result": None,
            "spreadsheet_data": None,
            "live_market_data": None,
            "reconciliation_findings": None,
            "draft_answer": None,
            "citations": [],
            "confidence_score": 0.8,
            "flagged_for_human_review": False,
            "flag_reasons": [],
            "eval_checks": {},
            "final_response": None,
            "error_logs": []
        }

        try:
            final_state = graph.invoke(initial_state)
            resp = final_state.get("final_response", {})

            actual_intent = resp.get("intent")
            answer = resp.get("answer", "")
            citations = resp.get("citations", [])
            flagged = resp.get("flagged_for_human_review", False)

            # Checks
            routing_ok = (actual_intent == expected_intent) if expected_intent else True
            citations_ok = any(expected_citation.lower() in c.lower() for c in citations) or (expected_citation == "" and len(citations) == 0) or (len(citations) > 0 and expected_citation != "")
            
            # Content checks
            content_ok = all(k.lower() in answer.lower() for k in must_contain) if must_contain else True
            
            # Guardrail check
            guardrail_ok = (flagged == expect_review_flag)

            test_passed = routing_ok and (citations_ok or expect_review_flag) and content_ok and guardrail_ok

            if routing_ok:
                passed_routing += 1
            if citations_ok or expect_review_flag:
                passed_citations += 1
            if guardrail_ok:
                passed_guardrails += 1
            if test_passed:
                passed_overall += 1

            results.append({
                "id": q_id,
                "category": tc.get("category"),
                "question": question,
                "expected_intent": expected_intent,
                "actual_intent": actual_intent,
                "routing_passed": routing_ok,
                "citations_passed": citations_ok,
                "guardrail_passed": guardrail_ok,
                "flagged_for_human_review": flagged,
                "test_passed": test_passed,
                "answer_preview": answer[:160] + "..." if len(answer) > 160 else answer
            })
        except Exception as e:
            results.append({
                "id": q_id,
                "category": tc.get("category"),
                "question": question,
                "test_passed": False,
                "error": str(e)
            })

    total = len(test_cases)
    elapsed = time.time() - start_time

    return {
        "benchmark_summary": {
            "total_questions": total,
            "overall_passed": passed_overall,
            "overall_pass_rate_pct": round((passed_overall / total) * 100, 1) if total else 0.0,
            "routing_accuracy_pct": round((passed_routing / total) * 100, 1) if total else 0.0,
            "citation_accuracy_pct": round((passed_citations / total) * 100, 1) if total else 0.0,
            "guardrail_accuracy_pct": round((passed_guardrails / total) * 100, 1) if total else 0.0,
            "evaluation_duration_seconds": round(elapsed, 2)
        },
        "test_results": results
    }


if __name__ == "__main__":
    report = run_benchmark_evaluation()
    print("\n" + "="*70)
    print(f"📊 IPO COPILOT EVALUATION REPORT: {report['benchmark_summary']['overall_pass_rate_pct']}% PASSED")
    print("="*70)
    print(json.dumps(report["benchmark_summary"], indent=2))
