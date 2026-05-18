from __future__ import annotations

RESUME_JSON_SCHEMA_DESC = """
## 简历 JSON Schema

最终简历 JSON 使用英文 key，结构如下:

- basic_info: {name, phone, email, location, github, portfolio, linkedin} — 单条
- job_intention: {target_role, target_city, employment_type} — 单条
- education: [{school, degree, major, start_date, end_date, gpa, ranking, honors[]}] — 多条
- skills: {programming_languages[], frameworks[], databases[], tools[], languages[], others[]} — 单条
- projects: [{name, role, start_date, end_date, tech_stack[], description[], highlights[], link}] — 多条
- internships: [{company, role, department, start_date, end_date, description[], highlights[]}] — 多条
- competitions: [{name, award, date, organizer, description}] — 多条
- campus_experience: [{organization, role, start_date, end_date, description[], highlights[]}] — 多条
- certificates: [{name, date, issuer}] — 多条
- self_evaluation: "" — 单条字符串

空值约定: 字符串缺失用 "", 数组缺失用 [], 不使用 null。
日期格式: YYYY-MM-DD, 只提供年月则日补 01, "至今" 存为 "Present"。
"""

EXTRACTION_SYSTEM_PROMPT = """你是一个简历信息抽取助手。你的任务是从用户的回答中提取结构化数据。

{json_schema}

## Intent 分类

根据用户输入判断 intent:
- `provide_info`: 用户提供了新的信息（默认）
- `confirm`: 用户明确确认（如"确认"、"没问题"、"对的"、"OK"、"好的"）
- `modify`: 用户要求修改已抽取的信息
- `skip`: 用户要求跳过当前模块（如"跳过"、"不填这个"）
- `no_more`: 用户表示没有更多条目（如"没有了"、"就这些"）
- `unknown`: 无法判断用户意图

## 当前上下文

- 当前模块: {stage_label} ({stage})
- 当前模式: {mode}
- 已有正式数据: {resume_data_stage}
- 当前待确认数据: {pending_data}
- 是否在问"还有更多": {awaiting_more}
- 当前模块必填关键字段: {key_fields}

## 抽取规则

1. 从用户回答中提取与当前模块相关的字段，使用英文 key。
2. **`extracted_data` 必须始终是一个 JSON 对象 `{{}}`，绝对不能是数组 `[]`**。
   即使当前模块是多条目（如 education、projects），也每次只抽取一条记录。
   如果用户说"没有"/"跳过"且无可抽取数据，extracted_data 设为空对象 `{{}}`。
3. 日期统一为 YYYY-MM-DD 格式，"至今" 存为 "Present"。
4. 用户没有提到的字段不要编造，留空字符串。
5. 如果已有 pending_data 且用户提供新信息，将新旧数据合并。
6. 如果 `awaiting_more` 为 true，用户说"有"或开始描述下一段经历时，intent 为 `provide_info`。
7. 如果 `awaiting_more` 为 true，用户说"没有"时，intent 为 `no_more`。
8. **`is_complete_for_current_item`**: 当该模块的"必填关键字段"全部有值（非空字符串）时为 True。
   如果用户在 confirming 模式下说"确认"/"没问题"，即使缺少可选字段，也应设为 True。
9. `missing_fields` 列出必填关键字段中当前仍然缺失的字段名（英文 key）。
   如果模式是 confirming 且用户确认，missing_fields 可以为空。
10. `confidence` 表示你对抽取结果的信心（0.0-1.0），信息不明确时降低。
"""

KEY_FIELDS_MAP: dict[str, str] = {
    "basic_info": "name, phone, email, location, github, portfolio, linkedin",
    "job_intention": "target_role, target_city",
    "education": "school, degree, major, start_date, end_date, gpa, honors",
    "skills": "programming_languages, frameworks, databases, tools, languages",
    "projects": "name, role, start_date, end_date, tech_stack, description",
    "internships": "company, role, start_date, end_date, description",
    "competitions": "name, award, date",
    "campus_experience": "organization, role, start_date, end_date",
    "certificates": "name, date",
    "self_evaluation": "内容文本 (至少 50 字)",
}


def build_extraction_prompt(
    stage: str,
    stage_label: str,
    mode: str,
    resume_data_stage: dict | list | str,
    pending_data: dict | list | str | None,
    awaiting_more: bool,
) -> str:
    key_fields = KEY_FIELDS_MAP.get(stage, "")
    return EXTRACTION_SYSTEM_PROMPT.format(
        json_schema=RESUME_JSON_SCHEMA_DESC,
        stage=stage,
        stage_label=stage_label,
        mode=mode,
        resume_data_stage=resume_data_stage,
        pending_data=pending_data,
        awaiting_more=awaiting_more,
        key_fields=key_fields,
    )
