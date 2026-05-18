from __future__ import annotations

import asyncio
import json
import uuid

from langchain_core.messages import AIMessage, HumanMessage

from src.config import load_config
from src.graph import build_graph
from src.storage.redis_client import save_state as redis_save_state
from src.storage.sqlite_client import init_db


def _last_assistant_reply(state: dict) -> str:
    reply = state.get("last_assistant_reply", "")
    if reply:
        return reply
    messages = state.get("messages", [])
    for m in reversed(messages):
        if isinstance(m, AIMessage):
            return str(m.content)
    return ""


async def run_cli(thread_id: str | None = None) -> None:
    load_config()
    init_db()

    graph = build_graph()

    if thread_id is None:
        thread_id = str(uuid.uuid4())

    config = {"configurable": {"thread_id": thread_id}}

    print("=" * 60)
    print("校招简历助手 — 对话式简历生成系统")
    print(f"会话 ID: {thread_id}")
    print("输入 /quit 或 /exit 退出，输入 /json 查看当前简历 JSON")
    print("=" * 60)
    print()

    # First invocation: get the opening question
    state = await graph.ainvoke(
        {"thread_id": thread_id},
        config,
    )
    reply = _last_assistant_reply(state)
    if reply:
        print(f"助手: {reply}")
        print()

    while True:
        try:
            user_input = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见！")
            break

        if not user_input:
            continue

        if user_input.lower() in ("/quit", "/exit"):
            print("再见！")
            break

        if user_input.lower() == "/json":
            resume = state.get("resume_data", {})
            print(json.dumps(resume, ensure_ascii=False, indent=2))
            print()
            continue

        if user_input.lower() == "/state":
            print(f"当前模块: {state.get('current_stage', '')}")
            print(f"模式: {state.get('mode', '')}")
            print(f"模块状态: {json.dumps(state.get('stage_status', {}), ensure_ascii=False)}")
            print(f"awaiting_more: {state.get('awaiting_more', False)}")
            print()
            continue

        print()
        state = await graph.ainvoke(
            {"messages": [HumanMessage(content=user_input)]},
            config,
        )

        reply = _last_assistant_reply(state)
        if reply:
            print(f"助手: {reply}")
            print()

        # Backup to Redis if available
        redis_save_state(thread_id, dict(state))

        if state.get("mode") == "completed":
            print("=" * 60)
            print("简历采集完成！最终 JSON:")
            print("=" * 60)
            resume = state.get("resume_data", {})
            print(json.dumps(resume, ensure_ascii=False, indent=2))
            break


def main() -> None:
    asyncio.run(run_cli())


if __name__ == "__main__":
    main()
