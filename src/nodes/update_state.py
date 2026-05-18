from __future__ import annotations

import json
from pathlib import Path

from src.modules.registry import (
    MODULE_NAMES,
    get_module,
    get_next_module,
    is_all_completed,
    is_multi,
    is_required,
)
from src.state import EMPTY_RESUME_DATA, INITIAL_STAGE_STATUS, ResumeState

INFO_JSON_PATH = Path(__file__).parent.parent / "info.json"


def _save_info_json(resume_data: dict) -> None:
    """Persist current resume_data to src/info.json after each confirmation."""
    INFO_JSON_PATH.write_text(
        json.dumps(resume_data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _advance_module(state: dict) -> dict:
    """Move to the next pending module or mark as completed."""
    next_stage = get_next_module(state["current_stage"], state["stage_status"])
    updates: dict = {}
    if next_stage is None:
        if is_all_completed(state["stage_status"]):
            updates["mode"] = "completed"
        else:
            pass
    else:
        updates["current_stage"] = next_stage
        updates["stage_status"] = dict(state["stage_status"])
        updates["stage_status"][next_stage] = "collecting"
        updates["mode"] = "collecting"
        updates["pending_data"] = None
        updates["awaiting_more"] = False
        module = get_module(next_stage)
        if module["multi"]:
            updates["resume_data"] = dict(state["resume_data"])
            if not updates["resume_data"].get(next_stage):
                updates["resume_data"][next_stage] = []
    return updates


def _entry_count(state: dict, stage: str) -> int:
    data = state.get("resume_data", {}).get(stage)
    if isinstance(data, list):
        return len(data)
    return 0


def update_state_node(state: ResumeState) -> dict:
    extraction = state.get("last_extraction")

    # 5.1 Initialization — first call, no extraction yet
    if extraction is None or state.get("current_stage", "") == "":
        return _handle_initialization(state)

    mode = state.get("mode", "collecting")
    stage = extraction.get("stage", state.get("current_stage", "basic_info"))
    intent = extraction.get("intent", "unknown")
    is_complete = extraction.get("is_complete_for_current_item", False)
    extracted_data = extraction.get("extracted_data", {})
    # Defensive: coerce empty list to empty dict
    if isinstance(extracted_data, list):
        extracted_data = {}
    missing_fields = extraction.get("missing_fields", [])
    awaiting_more = state.get("awaiting_more", False)
    current_stage = state.get("current_stage", stage)
    required = is_required(current_stage)
    multi = is_multi(current_stage)
    count = _entry_count(state, current_stage)

    if mode == "collecting":
        return _handle_collecting(
            state, current_stage, intent, is_complete, extracted_data,
            missing_fields, awaiting_more, required, multi, count,
        )
    elif mode == "confirming":
        return _handle_confirming(
            state, current_stage, intent, extracted_data,
            missing_fields, required, multi, count, is_complete,
        )
    else:
        return {}


def _handle_initialization(state: dict) -> dict:
    if state.get("current_stage", "") != "":
        return {}

    first_stage = MODULE_NAMES[0]
    stage_status = dict(INITIAL_STAGE_STATUS)
    stage_status[first_stage] = "collecting"
    resume_data = dict(EMPTY_RESUME_DATA)

    return {
        "current_stage": first_stage,
        "mode": "collecting",
        "stage_status": stage_status,
        "resume_data": resume_data,
        "pending_data": None,
        "awaiting_more": False,
    }


def _handle_collecting(
    state: dict,
    stage: str,
    intent: str,
    is_complete: bool,
    extracted_data: dict,
    missing_fields: list[str],
    awaiting_more: bool,
    required: bool,
    multi: bool,
    count: int,
) -> dict:
    if intent == "skip":
        if required:
            return {"last_skip_rejected": True}
        updates = {"stage_status": dict(state["stage_status"])}
        updates["stage_status"][stage] = "passed"
        advance = _advance_module({**state, **updates})
        updates.update(advance)
        return updates

    if intent == "no_more":
        if awaiting_more:
            new_status = dict(state["stage_status"])
            if count >= 1:
                new_status[stage] = "completed"
            elif not required:
                new_status[stage] = "passed"
            else:
                return {"last_skip_rejected": True}
            merged = {**state, "stage_status": new_status}
            updates = {"stage_status": new_status, "awaiting_more": False}
            advance = _advance_module(merged)
            updates.update(advance)
            return updates
        else:
            if not required:
                updates = {"stage_status": dict(state["stage_status"])}
                updates["stage_status"][stage] = "passed"
                advance = _advance_module({**state, **updates})
                updates.update(advance)
                return updates
            else:
                return {"last_skip_rejected": True}

    if intent in ("provide_info", "confirm", "modify", "unknown"):
        if awaiting_more:
            return {
                "awaiting_more": False,
                "pending_data": extracted_data if extracted_data else None,
            }

        # Merge new extraction with existing pending_data
        existing = state.get("pending_data")
        if isinstance(existing, dict) and isinstance(extracted_data, dict):
            merged_data = {**existing, **extracted_data}
        elif extracted_data:
            merged_data = extracted_data
        else:
            merged_data = existing

        # Go to confirming if:
        # 1. LLM says complete, or
        # 2. User explicitly confirms while there's pending data
        should_confirm = (
            (is_complete and merged_data)
            or (intent == "confirm" and merged_data)
        )

        if should_confirm:
            new_status = dict(state["stage_status"])
            new_status[stage] = "confirming"
            return {
                "pending_data": merged_data,
                "mode": "confirming",
                "stage_status": new_status,
            }
        else:
            return {
                "pending_data": merged_data,
            }

    return {}


def _handle_confirming(
    state: dict,
    stage: str,
    intent: str,
    extracted_data: dict,
    missing_fields: list[str],
    required: bool,
    multi: bool,
    count: int,
    is_complete: bool,
) -> dict:
    if intent == "confirm":
        if multi:
            resume_data = dict(state["resume_data"])
            if stage not in resume_data or not isinstance(resume_data[stage], list):
                resume_data[stage] = []
            else:
                resume_data[stage] = list(resume_data[stage])
            pending = state.get("pending_data")
            if pending and isinstance(pending, dict):
                resume_data[stage].append(pending)

            new_status = dict(state["stage_status"])
            new_status[stage] = "collecting"

            _save_info_json(resume_data)

            return {
                "resume_data": resume_data,
                "pending_data": None,
                "awaiting_more": True,
                "mode": "collecting",
                "stage_status": new_status,
            }
        else:
            resume_data = dict(state["resume_data"])
            pending = state.get("pending_data")
            resume_data[stage] = pending if pending else {}

            _save_info_json(resume_data)

            new_status = dict(state["stage_status"])
            new_status[stage] = "completed"

            merged = {
                **state,
                "resume_data": resume_data,
                "stage_status": new_status,
            }
            updates = {
                "resume_data": resume_data,
                "stage_status": new_status,
                "pending_data": None,
            }
            advance = _advance_module(merged)
            updates.update(advance)
            return updates

    if intent in ("modify", "provide_info"):
        existing = state.get("pending_data", {})
        if isinstance(existing, dict) and extracted_data:
            updated = {**existing, **extracted_data}
        elif extracted_data:
            updated = extracted_data
        else:
            updated = existing
        return {"pending_data": updated}

    if intent == "skip":
        if not required:
            if multi:
                resume_data = dict(state["resume_data"])
                if count == 0:
                    new_status = dict(state["stage_status"])
                    new_status[stage] = "passed"
                    merged = {**state, "stage_status": new_status}
                    updates = {
                        "stage_status": new_status,
                        "pending_data": None,
                        "awaiting_more": False,
                    }
                    advance = _advance_module(merged)
                    updates.update(advance)
                    return updates

    return {}
