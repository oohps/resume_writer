from __future__ import annotations

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from src.nodes.generate_latex import generate_latex_node
from src.nodes.messages import append_assistant_message_node, append_user_message_node
from src.nodes.process_info import process_info_node
from src.nodes.question import question_node
from src.nodes.route import route_next_action
from src.nodes.update_state import update_state_node
from src.state import ResumeState


def build_graph() -> StateGraph:
    builder = StateGraph(ResumeState)

    builder.add_node("append_user_message", append_user_message_node)
    builder.add_node("process_info", process_info_node)
    builder.add_node("update_state", update_state_node)
    builder.add_node("question_node", question_node)
    builder.add_node("append_assistant_message", append_assistant_message_node)
    builder.add_node("generate_latex", generate_latex_node)

    builder.add_edge(START, "append_user_message")
    builder.add_edge("append_user_message", "process_info")
    builder.add_edge("process_info", "update_state")
    builder.add_conditional_edges(
        "update_state",
        route_next_action,
        {
            "question_node": "question_node",
            "generate_latex": "generate_latex",
            "END": END,
        },
    )
    builder.add_edge("question_node", "append_assistant_message")
    builder.add_edge("generate_latex", "question_node")
    builder.add_edge("append_assistant_message", END)

    checkpointer = InMemorySaver()
    return builder.compile(checkpointer=checkpointer)
