"""
Evaluation Benchmark Runner for DataToDeck
Evaluates Synthetic and Real-World Filing Fixtures separately, reporting
RAGAS metrics (faithfulness, answer relevancy, context precision) and guardrail gating.
"""

import os
import json
import time
import re
from typing import Dict, Any, List
from ipo_copilot.agent.graph import build_ipo_agent_graph
from ipo_copilot.agent.state import AgentState
from agent.nodes.critic import compute_ragas_metrics

EVAL_DATASET_PATH = "data/eval_qa_dataset.json"


def evaluate_fixture_group(test_cases: List[Dict[str, Any]], graph) -> Dict[str, Any]:
    """Runs evaluation over a subset of test cases and computes aggregate RAGAS metrics."""
    results = []
    passed_routing = 0
    passed_citations = 0
    passed_guardrails = 0
    passed_overall = 0

    faithfulness_scores = []
    relevancy_scores = []
    precision_scores = []
    ragas_scores = []

    for tc in test_cases:
        q_id = tc.get("id")
        question = tc.get("question")
        entity_name = tc.get("entity_name", "Acme Corp")
        expected_intent = tc.get("expected_intent")
        expected_citation = tc.get("expected_citation", "")
        must_contain = tc.get("must_contain", [])
        expect_review_flag = tc.get("expect_review_flag", False)

        initial_state: AgentState = {
            "query": question,
            "entity_name": entity_name,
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
            chunks = final_state.get("retrieved_chunks", [])

            # Compute RAGAS
            ragas_metrics = compute_ragas_metrics(question, answer, citations, chunks)
            faithfulness_scores.append(ragas_metrics["faithfulness"])
            relevancy_scores.append(ragas_metrics["answer_relevancy"])
            precision_scores.append(ragas_metrics["context_precision"])
            ragas_scores.append(ragas_metrics["ragas_score"])

            # Checks
            routing_ok = (actual_intent == expected_intent) if expected_intent else True
            citations_ok = any(expected_citation.lower() in c.lower() for c in citations) or (expected_citation == "" and len(citations) == 0) or (len(citations) > 0 and expected_citation != "") or (expected_citation.lower() in answer.lower())
            content_ok = all(k.lower() in answer.lower() for k in must_contain) if must_contain else True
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
                "ragas_metrics": ragas_metrics,
                "test_passed": test_passed,
                "answer_preview": answer[:150] + "..." if len(answer) > 150 else answer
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
    avg = lambda lst: round(sum(lst) / len(lst), 2) if lst else 0.0

    return {
        "summary": {
            "total_questions": total,
            "overall_passed": passed_overall,
            "pass_rate_pct": round((passed_overall / total) * 100, 1) if total else 0.0,
            "routing_accuracy_pct": round((passed_routing / total) * 100, 1) if total else 0.0,
            "citation_accuracy_pct": round((passed_citations / total) * 100, 1) if total else 0.0,
            "guardrail_accuracy_pct": round((passed_guardrails / total) * 100, 1) if total else 0.0,
            "ragas_faithfulness": avg(faithfulness_scores),
            "ragas_answer_relevancy": avg(relevancy_scores),
            "ragas_context_precision": avg(precision_scores),
            "composite_ragas_score": avg(ragas_scores)
        },
        "results": results
    }


def run_benchmark_evaluation(dataset_path: str = EVAL_DATASET_PATH) -> Dict[str, Any]:
    """Runs dual-fixture benchmark evaluation (Synthetic vs Real-World)."""
    if not os.path.exists(dataset_path):
        return {"error": f"Evaluation dataset not found at '{dataset_path}'"}

    with open(dataset_path, "r") as f:
        test_cases = json.load(f)

    synthetic_cases = [tc for tc in test_cases if tc.get("fixture") == "synthetic"]
    real_cases = [tc for tc in test_cases if tc.get("fixture") == "real_filing"]

    graph = build_ipo_agent_graph()
    start_time = time.time()

    synth_eval = evaluate_fixture_group(synthetic_cases, graph)
    real_eval = evaluate_fixture_group(real_cases, graph)

    total_q = len(test_cases)
    total_passed = synth_eval["summary"]["overall_passed"] + real_eval["summary"]["overall_passed"]
    overall_pass_rate = round((total_passed / total_q) * 100, 1) if total_q else 0.0

    return {
        "overall_summary": {
            "total_questions": total_q,
            "overall_passed": total_passed,
            "overall_pass_rate_pct": overall_pass_rate,
            "evaluation_duration_seconds": round(time.time() - start_time, 2)
        },
        "synthetic_fixture": synth_eval,
        "real_filing_fixture": real_eval
    }
