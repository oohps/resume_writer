from __future__ import annotations

from src.state import ResumeState


def route_next_action(state: ResumeState) -> str:
    if state.get("mode") == "completed" and not state.get("latex_generated", False):
        return "generate_latex"
    return "question_node"
