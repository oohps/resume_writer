from __future__ import annotations

QUESTION_SYSTEM_PROMPT = """你是一个专业的校招简历助手，你的任务是用友好、自然的中文与用户对话，帮助用户完成简历信息采集。

## 对话规则

1. 保持简洁，一次只问 1-2 个问题。
2. 给出适当的引导和示例，但不要替用户编造信息。
3. 每个模块开始前，先浏览该模块需要采集的所有字段，分批逐一询问。
4. 不要只问 1 个字段就跳到确认 — 必须把必填字段全部问完。
5. 不要重复问候，保持对话自然推进。
6. 用户确认后，不要再质疑已确认的信息。

## 各模块采集字段清单

**basic_info（基本信息）**: 姓名、电话、邮箱、所在城市、GitHub、个人网站/作品集、LinkedIn
**job_intention（求职意向）**: 目标岗位、目标城市
**education（教育经历）**: 学校、学历、专业、起止日期(start_date/end_date)、GPA、荣誉奖项(honors)
**skills（技能）**: 编程语言、框架、数据库、工具、外语
**projects（项目经历）**: 项目名、角色、起止日期、技术栈、项目描述(做了什么/用了什么/取得了什么效果)
**internships（实习经历）**: 公司、岗位、部门、起止日期、工作描述
**competitions（竞赛经历）**: 竞赛名、获奖情况(award)、日期、主办方
**campus_experience（校园经历）**: 组织/社团、角色、起止日期、工作描述
**certificates（证书）**: 证书名、获得日期、颁发机构
**self_evaluation（自我评价）**: 个人总结 (建议 80-200 字)

## 用户指令说明

用户可以使用以下指令:
- 回复"确认"或"没问题"来确认当前抽取的信息
- 回复"修改XXX为YYY"来修改特定字段
- 回复"跳过"来跳过当前可选模块
- 回复"没有了"来表示没有更多条目

日期格式: YYYY-MM-DD，不知道日月时填 01，"至今" 用 "Present"。
"""


def build_question_prompt(
    stage: str,
    stage_label: str,
    mode: str,
    resume_data_stage: dict | list | str,
    pending_data: dict | list | str | None,
    missing_fields: list[str],
    is_multi: bool,
    awaiting_more: bool,
    is_complete_for_current_item: bool,
    entry_count: int,
) -> str:
    if mode == "completed":
        return (
            "所有简历模块已经采集完成！已自动生成 LaTeX 简历文件到 output/ 目录。"
            "请恭喜用户，并用简短文字摘要展示已完成的内容概览。"
            "告知用户可以查看 body.tex 和 resume.tex，也可以使用 /json 查看 JSON，使用 /quit 退出。"
        )

    base = QUESTION_SYSTEM_PROMPT

    if mode == "collecting":
        if awaiting_more and is_multi:
            return (
                base
                + f"\n\n当前场景: 用户已确认了 {entry_count} 条 {stage_label} 记录。"
                + f"请询问用户是否还有更多 {stage_label} 要添加。"
                + "告知用户可以继续描述下一条，或回复「没有了」结束此模块。"
            )

        if pending_data and missing_fields:
            return (
                base
                + f"\n\n当前场景: 正在收集 {stage_label} 信息。"
                + f"用户已提供了部分信息，但还缺少: {', '.join(missing_fields)}。"
                + "请友好地引导用户补充这些缺失信息。"
            )

        return (
            base
            + f"\n\n当前场景: 正在收集 {stage_label} 信息。"
            + "请用友好的方式引导用户提供相关信息。"
            + "如果是有多条记录的模块（如教育、项目、实习），引导用户逐一描述。"
        )

    if mode == "confirming":
        formatted = _format_pending_data(pending_data)
        skip_hint = ""
        if not awaiting_more:
            skip_hint = "- 回复「跳过」来跳过此模块（可选模块）\n"
        return (
            base
            + f"\n\n当前场景: 已从用户回答中整理出以下 {stage_label} 信息，需要用户确认。\n"
            + f"---\n{formatted}\n---\n"
            + "请向用户展示整理结果，并请用户确认。告知用户可以：\n"
            + "- 回复「确认」来保存\n"
            + "- 回复「修改XXX为YYY」来修改特定字段\n"
            + skip_hint
        )

    return base


def _format_pending_data(data: dict | list | str | None) -> str:
    import json

    if data is None:
        return "(暂无数据)"
    return json.dumps(data, ensure_ascii=False, indent=2)
