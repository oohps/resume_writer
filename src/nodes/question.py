from __future__ import annotations

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_deepseek import ChatDeepSeek

from src.config import get_config
from src.modules.registry import get_module, is_multi as module_is_multi
from src.prompts.question import build_question_prompt
from src.state import ResumeState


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


def question_node(state: ResumeState) -> dict:
    current_stage = state.get("current_stage", "basic_info")
    mode = state.get("mode", "collecting")
    module = get_module(current_stage)
    stage_label = module["label"]
    multi = module_is_multi(current_stage)
    awaiting_more = state.get("awaiting_more", False)
    pending_data = state.get("pending_data")
    resume_data_stage = state.get("resume_data", {}).get(current_stage, {})

    skip_rejected = state.get("last_skip_rejected", False)

    extraction = state.get("last_extraction", {}) or {}
    missing_fields = extraction.get("missing_fields", [])
    is_complete = extraction.get("is_complete_for_current_item", False)

    entry_count = 0
    if isinstance(resume_data_stage, list):
        entry_count = len(resume_data_stage)

    prompt = build_question_prompt(
        stage=current_stage,
        stage_label=stage_label,
        mode=mode,
        resume_data_stage=resume_data_stage,
        pending_data=pending_data,
        missing_fields=missing_fields,
        is_multi=multi,
        awaiting_more=awaiting_more,
        is_complete_for_current_item=is_complete,
        entry_count=entry_count,
    )

    if skip_rejected:
        prompt += (
            f"\n\n重要: 用户试图跳过 {stage_label}，但这是必填模块。"
            f"请礼貌地告知用户此模块为必填，需要提供相关信息。"
        )

    model = _get_model()
    response = model.invoke([
        SystemMessage(content=prompt),
        HumanMessage(content="请生成合适的回复。"),
    ])

    return {
        "last_assistant_reply": response.content,
        "last_skip_rejected": False,
    }
