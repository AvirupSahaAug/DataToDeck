"""
Critic Node: Performs quality evaluation and validation of analytical outputs, charts, and PPTX deck.
"""

import os
from agent.state import AgentState


def critic_node(state: AgentState) -> dict:
    """Evaluates artifact validity and decides if refinement loop is needed."""
    pptx_path = state.get("final_pptx_path", "")
    deck_spec = state.get("deck_spec", {})
    generated_charts = state.get("generated_charts", [])
    iteration_count = state.get("iteration_count", 1)

    issues = []

    # Check 1: PPTX deck file exists and is valid
    if not pptx_path or not os.path.exists(pptx_path):
        issues.append(f"PPTX file not found at '{pptx_path}'")
    elif os.path.getsize(pptx_path) < 5000:
        issues.append(f"PPTX file size is suspiciously small: {os.path.getsize(pptx_path)} bytes")

    # Check 2: Charts created
    if not generated_charts:
        issues.append("No visualization charts were successfully generated.")
    else:
        for c in generated_charts:
            p = c.get("path")
            if not os.path.exists(p):
                issues.append(f"Chart file '{p}' is missing.")

    # Check 3: Slide count
    slides = deck_spec.get("slides", [])
    if len(slides) < 3:
        issues.append(f"Deck only has {len(slides)} slides; expected at least 4 slides.")

    if not issues:
        return {
            "is_approved": True,
            "critique_feedback": "All analytical artifacts, charts, and PowerPoint slides verified successfully."
        }
    else:
        feedback = "Quality checks flagged issues: " + "; ".join(issues)
        # If we exceeded max iterations (2), approve with notes to prevent infinite loops
        if iteration_count >= 2:
            return {
                "is_approved": True,
                "critique_feedback": f"Approved with warnings after {iteration_count} iterations. {feedback}"
            }
        else:
            return {
                "is_approved": False,
                "critique_feedback": feedback,
                "iteration_count": iteration_count + 1
            }
