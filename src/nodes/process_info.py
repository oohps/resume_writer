from __future__ import annotations

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_deepseek import ChatDeepSeek

from src.config import get_config
from src.modules.registry import get_module
from src.prompts.extraction import build_extraction_prompt
from src.state import ExtractionResult, ResumeState


_model: ChatDeepSeek | None = None


def _get_model() -> ChatDeepSeek:
    global _model
    if _model is not None:
        return _model

    cfg = get_config().llm
    _model = ChatDeepSeek(
        model=cfg.model,
        temperature=cfg.temperature,
    )
    return _model


def process_info_node(state: ResumeState) -> dict:
    messages = state.get("messages", [])
    if not messages:
        return {"last_extraction": None}

    last_user_msg = None
    last_assistant_msg = None
    for m in reversed(messages):
        if isinstance(m, HumanMessage) and last_user_msg is None:
            last_user_msg = m.content
        if isinstance(m, AIMessage) and last_assistant_msg is None:
            last_assistant_msg = m.content
        if last_user_msg is not None and last_assistant_msg is not None:
            break

    if last_user_msg is None:
        return {"last_extraction": None}

    current_stage = state.get("current_stage", "basic_info")
    module = get_module(current_stage)
    stage_label = module["label"]

    system_prompt = build_extraction_prompt(
        stage=current_stage,
        stage_label=stage_label,
        mode=state.get("mode", "collecting"),
        resume_data_stage=state.get("resume_data", {}).get(current_stage, {}),
        pending_data=state.get("pending_data"),
        awaiting_more=state.get("awaiting_more", False),
    )

    model = _get_model()
    structured_model = model.with_structured_output(ExtractionResult)

    result: ExtractionResult = structured_model.invoke([
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"上一轮系统问题: {last_assistant_msg or '(无)'}\n用户回答: {last_user_msg}"),
    ])

    return {"last_extraction": result.model_dump()}
