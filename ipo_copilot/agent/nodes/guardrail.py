"""
Eval & Guardrail Node for IPO Copilot
Enforces correctness rubrics, source traceability checks, cross-document reconciliation alerts,
and gates low-confidence answers behind a Human Review barrier.
"""

import re
from typing import Dict, Any, List
from ipo_copilot.agent.state import AgentState


def guardrail_eval_node(state: AgentState) -> Dict[str, Any]:
    """Runs quality rubrics and gates low-confidence or unverified outputs."""
    draft_answer = state.get("draft_answer", "")
    citations = state.get("citations", [])
    confidence_score = state.get("confidence_score", 0.8)
    query = state.get("query", "")
    intent = state.get("intent", "PDF_RAG")

    flag_reasons = []
    eval_checks = {
        "source_traceability_passed": False,
        "cross_doc_reconciliation_passed": True,
        "staleness_check_passed": True,
        "confidence_threshold_passed": False
    }

    # 1. Staleness / Future Speculation Check (e.g. 2030, 2040, FY35)
    if re.search(r'\b(FY2[6-9]|FY3\d|FY4\d|202[6-9]|20[3-5]\d|projected\s*20\d\d)\b', query, re.I):
        eval_checks["staleness_check_passed"] = False
        flag_reasons.append("Future Speculation / Out of Scope: Query requests forward-looking projections beyond regulatory filing period.")
        confidence_score = min(confidence_score, 0.35)

    # 2. Source Traceability Check (must have citation or SQL audit)
    has_citations = len(citations) > 0 or ("[" in draft_answer and "]" in draft_answer) or "Audit Query:" in draft_answer
    if has_citations:
        eval_checks["source_traceability_passed"] = True
    else:
        flag_reasons.append("Unverified claim: Output lacks explicit source citations or cell/page references.")

    # 3. Check for out-of-scope / unanswerable query
    if "no relevant" in draft_answer.lower() or "no records matched" in draft_answer.lower() or "not found" in draft_answer.lower():
        confidence_score = min(confidence_score, 0.45)
        flag_reasons.append("Insufficient data: Ingested documents do not contain direct evidence for this query.")

    # 4. Check for Discrepancy flags in reconciliation
    if state.get("reconciliation_findings"):
        discrepancies = [r for r in state["reconciliation_findings"] if r.get("status") == "DISCREPANCY"]
        if discrepancies:
            eval_checks["cross_doc_reconciliation_passed"] = False
            flag_reasons.append(f"Audit Discrepancy: Detected {len(discrepancies)} conflicting figures between spreadsheet and PDF filing.")

    # 5. Confidence Threshold Gating
    is_confidence_pass = confidence_score >= 0.70 and len(flag_reasons) == 0
    eval_checks["confidence_threshold_passed"] = is_confidence_pass

    flagged_for_human_review = not is_confidence_pass

    # Build finalized response
    final_output = {
        "query": query,
        "intent": intent,
        "answer": draft_answer,
        "citations": citations,
        "confidence_score": round(confidence_score, 2),
        "flagged_for_human_review": flagged_for_human_review,
        "flag_reasons": flag_reasons,
        "eval_checks": eval_checks
    }

    # If flagged, append review banner to formatted output
    if flagged_for_human_review:
        warning_banner = (
            "\n\n---\n"
            "⚠️ **GUARDRAIL ALERT — FLAGGED FOR HUMAN REVIEW**\n"
            f"- **Confidence Score:** {confidence_score*100:.0f}%\n"
            "- **Review Reasons:**\n" + "\n".join([f"  • {r}" for r in flag_reasons])
        )
        final_output["formatted_answer"] = draft_answer + warning_banner
    else:
        final_output["formatted_answer"] = draft_answer

    return {
        "eval_checks": eval_checks,
        "confidence_score": confidence_score,
        "flagged_for_human_review": flagged_for_human_review,
        "flag_reasons": flag_reasons,
        "final_response": final_output
    }
