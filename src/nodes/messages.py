from __future__ import annotations

from langchain_core.messages import AIMessage, HumanMessage

from src.state import ResumeState
from src.storage.sqlite_client import save_message as sqlite_save


def append_user_message_node(state: ResumeState) -> dict:
    messages = state.get("messages", [])
    for m in reversed(messages):
        if isinstance(m, HumanMessage):
            sqlite_save(
                state.get("thread_id", ""),
                "user",
                str(m.content),
                state.get("current_stage", ""),
            )
            break
    return {}


def append_assistant_message_node(state: ResumeState) -> dict:
    assistant_reply = state.get("last_assistant_reply", "")
    if not assistant_reply:
        return {}

    sqlite_save(
        state.get("thread_id", ""),
        "assistant",
        assistant_reply,
        state.get("current_stage", ""),
    )

    msg = AIMessage(content=assistant_reply)
    return {"messages": [msg]}
