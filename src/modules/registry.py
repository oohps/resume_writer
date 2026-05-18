from __future__ import annotations

from typing import Any

MODULE_NAMES = [
    "basic_info",
    "job_intention",
    "education",
    "skills",
    "projects",
    "internships",
    "competitions",
    "campus_experience",
    "certificates",
    "self_evaluation",
]

MODULES: dict[str, dict[str, Any]] = {
    "basic_info": {
        "name": "basic_info",
        "required": True,
        "multi": False,
        "label": "基本信息",
        "key_fields": ["name", "phone", "email"],
    },
    "job_intention": {
        "name": "job_intention",
        "required": True,
        "multi": False,
        "label": "求职意向",
        "key_fields": ["target_role"],
    },
    "education": {
        "name": "education",
        "required": True,
        "multi": True,
        "label": "教育经历",
        "key_fields": ["school", "degree", "major"],
    },
    "skills": {
        "name": "skills",
        "required": True,
        "multi": False,
        "label": "技能",
        "key_fields": ["programming_languages"],
    },
    "projects": {
        "name": "projects",
        "required": True,
        "multi": True,
        "label": "项目经历",
        "key_fields": ["name"],
    },
    "internships": {
        "name": "internships",
        "required": False,
        "multi": True,
        "label": "实习经历",
        "key_fields": ["company", "role"],
    },
    "competitions": {
        "name": "competitions",
        "required": False,
        "multi": True,
        "label": "竞赛经历",
        "key_fields": ["name"],
    },
    "campus_experience": {
        "name": "campus_experience",
        "required": False,
        "multi": True,
        "label": "校园经历",
        "key_fields": ["organization", "role"],
    },
    "certificates": {
        "name": "certificates",
        "required": False,
        "multi": True,
        "label": "证书",
        "key_fields": ["name"],
    },
    "self_evaluation": {
        "name": "self_evaluation",
        "required": False,
        "multi": False,
        "label": "自我评价",
        "key_fields": [],
    },
}


def get_module(name: str) -> dict[str, Any]:
    return MODULES[name]


def get_next_module(current_stage: str, stage_status: dict[str, str]) -> str | None:
    try:
        idx = MODULE_NAMES.index(current_stage)
    except ValueError:
        return None

    for next_idx in range(idx + 1, len(MODULE_NAMES)):
        next_name = MODULE_NAMES[next_idx]
        if stage_status[next_name] == "pending":
            return next_name
    return None


def is_required(stage: str) -> bool:
    return MODULES[stage]["required"]


def is_multi(stage: str) -> bool:
    return MODULES[stage]["multi"]


def is_all_completed(stage_status: dict[str, str]) -> bool:
    for name in MODULE_NAMES:
        if stage_status[name] not in ("completed", "passed"):
            return False
    return True
