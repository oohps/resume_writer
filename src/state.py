from __future__ import annotations

from typing import Annotated, Literal

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field
from typing_extensions import TypedDict


class ResumeState(TypedDict):
    thread_id: str
    current_stage: str
    mode: str
    resume_data: dict
    pending_data: dict | list | str | None
    stage_status: dict[str, str]
    messages: Annotated[list[AnyMessage], add_messages]
    awaiting_more: bool
    last_extraction: dict | None
    last_assistant_reply: str
    last_skip_rejected: bool
    latex_generated: bool


IntentType = Literal["provide_info", "confirm", "modify", "skip", "no_more", "unknown"]


class ExtractionResult(BaseModel):
    intent: IntentType = Field(description="User's intent for this message")
    stage: str = Field(description="The resume module this data belongs to")
    extracted_data: dict | list = Field(description="Structured data extracted from user input, always use {} for empty")
    is_complete_for_current_item: bool = Field(
        description="Whether the current item has all required fields filled"
    )
    missing_fields: list[str] = Field(description="Required fields still missing")
    confidence: float = Field(description="Confidence score 0.0-1.0", ge=0.0, le=1.0)


INITIAL_STAGE_STATUS: dict[str, str] = {
    "basic_info": "pending",
    "job_intention": "pending",
    "education": "pending",
    "skills": "pending",
    "projects": "pending",
    "internships": "pending",
    "competitions": "pending",
    "campus_experience": "pending",
    "certificates": "pending",
    "self_evaluation": "pending",
}


EMPTY_RESUME_DATA: dict = {
    "basic_info": {},
    "job_intention": {},
    "education": [],
    "skills": {},
    "projects": [],
    "internships": [],
    "competitions": [],
    "campus_experience": [],
    "certificates": [],
    "self_evaluation": "",
}


def make_initial_state(thread_id: str) -> ResumeState:
    return ResumeState(
        thread_id=thread_id,
        current_stage="",
        mode="pending",
        resume_data=dict(EMPTY_RESUME_DATA),
        pending_data=None,
        stage_status=dict(INITIAL_STAGE_STATUS),
        messages=[],
        awaiting_more=False,
        last_extraction=None,
        last_assistant_reply="",
        last_skip_rejected=False,
        latex_generated=False,
    )
