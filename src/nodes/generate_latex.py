from __future__ import annotations

import json
from pathlib import Path

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langchain_deepseek import ChatDeepSeek

from src.config import get_config
from src.state import ResumeState

LATEX_DIR = Path(__file__).parent.parent.parent / "latex"
OUTPUT_DIR = Path(__file__).parent.parent.parent / "output"

_model: ChatDeepSeek | None = None


def _get_model() -> ChatDeepSeek:
    global _model
    if _model is not None:
        return _model
    cfg = get_config().llm
    _model = ChatDeepSeek(model=cfg.model, temperature=cfg.temperature)
    return _model


@tool
def read_latex_file(path: str) -> str:
    """Read a LaTeX template file from the latex/ directory.
    Available files and their purposes:
    - 'setting.cls': All custom LaTeX commands (\logosection, \datedline, \dateRange, \role, \biInfo, \tripleInfo, \basicContactInfo, \contactInfo, \name, etc.)
    - 'body.tex': Reference template showing section formatting and layout style

    Args:
        path: File name relative to latex/ directory, e.g. 'setting.cls' or 'body.tex'
    """
    file_path = LATEX_DIR / path
    if not file_path.exists():
        return f"Error: file '{path}' not found in latex/ directory"
    return file_path.read_text(encoding="utf-8")


@tool
def read_resume_json() -> str:
    """Get the complete collected resume data as a JSON string.
    Returns all confirmed resume data across all modules.
    """
    return _current_resume_json


@tool
def submit_latex_body(content: str) -> str:
    """Submit the final LaTeX body content for the resume.
    This is the complete body with all sections (education, projects, skills, etc.).
    Do NOT include \\begin{document} or \\end{document} — just the section content.

    Args:
        content: Complete LaTeX body with all section commands and itemizes
    """
    global _submitted_body
    _submitted_body = content
    return "Body content received. The resume will be assembled now."


# Module globals
_current_resume_json: str = ""
_submitted_body: str = ""

SYSTEM_PROMPT = """You are a LaTeX resume generator for campus recruitment.
Generate a complete resume body using the collected data and the LaTeX template commands.

## Workflow

Follow these steps in order:

1. **Read setting.cls** using `read_latex_file('setting.cls')` to learn available commands:
   - `\\logosection{{icon}}{{title}}` — Section header with icon
   - `\\datedline{{text}}{{date}}` — Left text + right-aligned date
   - `\\dateRange{{start}}{{end}}` — Date range inside \\datedline
   - `\\role{{role}}{{organization}}` — Italic role with org
   - `\\biInfo{{left}}{{right}}` — Two-column info
   - `\\tripleInfo{{a}}{{b}}{{c}}` — Three-column info

2. **Read body.tex reference** using `read_latex_file('body.tex')` to learn formatting patterns.

3. **Get resume data** using `read_resume_json()`.

4. **Submit the body** using `submit_latex_body` with the complete content.

## Icon → Section mapping

- \\faGraduationCap → 教育经历
- \\faSuitcase → 实习经历
- \\faWrench → 项目经历
- \\faCogs → 专业技能
- \\faTrophy → 竞赛经历
- \\faFileText → 证书
- \\faUsers → 校园经历
- \\faInfo → 自我评价

## Critical Rules

1. Only include modules that have non-empty data. Skip [] arrays, "" strings, {{}} objects.
2. Keep descriptions concise — 3-5 bullet points max per entry.
3. Use Chinese for all labels.
4. Dates as-is from JSON (YYYY-MM-DD or Present). Use `\\dateRange{{start}}{{end}}`.
5. Follow body.tex reference patterns exactly.
6. Do NOT invent info — only use what's in resume_data.
7. All LaTeX commands properly closed and balanced.
8. NO `\\begin{{document}}` or `\\end{{document}}`."""


def _execute_tool_call(tc: dict) -> str:
    name = tc["name"]
    args = tc.get("args", {})

    if name == "read_latex_file":
        return read_latex_file.invoke(args)
    elif name == "read_resume_json":
        return read_resume_json.invoke(args)
    elif name == "submit_latex_body":
        return submit_latex_body.invoke(args)
    return f"Unknown tool: {name}"


def _build_header(resume_data: dict) -> list[str]:
    """Build the LaTeX preamble: name, contact, job intention. Pure Python, no LLM."""
    basic_info = resume_data.get("basic_info", {})
    name = basic_info.get("name", "Your Name")
    phone = basic_info.get("phone", "")
    email = basic_info.get("email", "")
    github = basic_info.get("github", "")
    portfolio = basic_info.get("portfolio", "")
    linkedin = basic_info.get("linkedin", "")
    website = portfolio or github or linkedin or ""

    lines = [
        "\\documentclass{setting}",
        "\\begin{document}",
        "\\pagenumbering{gobble}",
        "",
        f"\\name{{{name}}}",
    ]

    if phone and email and website:
        lines.append(f"\\contactInfo{{{phone}}}{{{email}}}{{{website}}}")
    elif phone and email:
        lines.append(f"\\basicContactInfo{{{phone}}}{{{email}}}")

    job_intention = resume_data.get("job_intention", {})
    target_role = job_intention.get("target_role", "")
    target_city = job_intention.get("target_city", "")
    if target_role:
        role_line = target_role
        if target_city:
            role_line += f" — {target_city}"
        lines.append(f"\n\\centerline{{\\small\\textit{{{role_line}}}}}")

    lines.append("")
    return lines


def _build_footer(resume_data: dict) -> list[str]:
    """Build the tikz footer with social links."""
    basic_info = resume_data.get("basic_info", {})
    linkedin = basic_info.get("linkedin", "")
    github = basic_info.get("github", "")
    portfolio = basic_info.get("portfolio", "")

    footer_items = []
    if linkedin:
        footer_items.append(f"\\faLinkedinSquare \\ {linkedin}")
    if github:
        footer_items.append(f"\\faGithub \\ {github}")
    if portfolio:
        footer_items.append(f"\\faRssSquare \\ {portfolio}")

    if not footer_items:
        return []

    footer_str = " \\qquad ".join(footer_items)
    return [
        "\\begin{tikzpicture}[remember picture, overlay]",
        f"  \\node[anchor = south,fill=ICBlue,draw=none,minimum width=\\paperwidth,minimum height=1.5em,align=center,font=\\footnotesize,text=white] at ($(current page.south)$) {{{footer_str}}};",
        "\\end{tikzpicture}",
    ]


def generate_latex_node(state: ResumeState) -> dict:
    global _current_resume_json, _submitted_body
    _submitted_body = ""

    resume_data = state.get("resume_data", {})

    # Prepare resume JSON for the tools
    _current_resume_json = json.dumps(resume_data, ensure_ascii=False, indent=2)

    # Run agent loop — LLM reads template, reads data, generates body
    model = _get_model()
    tools = [read_latex_file, read_resume_json, submit_latex_body]
    model_with_tools = model.bind_tools(tools)

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content="请按 workflow 步骤：先读 setting.cls 了解命令，再读 body.tex 参考格式，然后读数据，最后用 submit_latex_body 提交完整 body 内容。"),
    ]

    max_iterations = 8
    latex_result = ""
    for _ in range(max_iterations):
        response = model_with_tools.invoke(messages)
        messages.append(response)

        tool_calls = getattr(response, "tool_calls", None)
        if not tool_calls:
            latex_result = response.content if response.content else ""
            break

        for tc in tool_calls:
            result = _execute_tool_call(tc)
            messages.append(ToolMessage(content=str(result), tool_call_id=tc["id"]))

    # Assemble standalone resume.tex: header + body inline + footer
    body_content = _submitted_body or latex_result or ""
    # Strip any \begin{document} / \end{document} the LLM might have included
    body_content = body_content.replace("\\begin{document}", "").replace("\\end{document}", "")

    lines = _build_header(resume_data)
    lines.append(body_content.strip())
    lines.append("")
    lines.extend(_build_footer(resume_data))
    lines.append("")
    lines.append("\\end{document}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    resume_path = OUTPUT_DIR / "resume.tex"
    resume_path.write_text("\n".join(lines), encoding="utf-8")

    return {
        "last_assistant_reply": latex_result or "简历已生成，请查看 output/resume.tex",
        "latex_generated": True,
    }
