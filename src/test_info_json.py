"""Test: directly feed info.json data into the graph and generate a standalone LaTeX resume.

Usage: python -m src.test_info_json
"""

import asyncio
import json
import shutil
import subprocess
import uuid
from pathlib import Path

from src.config import load_config
from src.graph import build_graph
from src.modules.registry import MODULE_NAMES
from src.state import EMPTY_RESUME_DATA

OUTPUT_DIR = Path(__file__).parent.parent / "output"
LATEX_DIR = Path(__file__).parent.parent / "latex"


def load_info_json() -> dict:
    """Load info.json and normalize to match the resume_data schema."""
    info_path = Path(__file__).parent / "info.json"
    raw = json.loads(info_path.read_text(encoding="utf-8"))

    resume_data = dict(EMPTY_RESUME_DATA)
    for key in MODULE_NAMES:
        if key in raw:
            resume_data[key] = raw[key]

    # Normalize self_evaluation: if it's a nested dict, extract the text
    se = resume_data.get("self_evaluation")
    if isinstance(se, dict):
        resume_data["self_evaluation"] = se.get("self_evaluation", "")

    return resume_data


def make_completed_state(thread_id: str, resume_data: dict) -> dict:
    """Build a state where all modules that have data are marked completed."""
    stage_status = {}
    for name in MODULE_NAMES:
        data = resume_data.get(name)
        is_empty = (
            data is None
            or data == ""
            or data == []
            or data == {}
        )
        stage_status[name] = "completed" if not is_empty else "passed"

    return {
        "thread_id": thread_id,
        "current_stage": MODULE_NAMES[-1],
        "mode": "completed",
        "resume_data": resume_data,
        "pending_data": None,
        "stage_status": stage_status,
        "messages": [],
        "awaiting_more": False,
        "last_extraction": None,
        "last_assistant_reply": "",
        "last_skip_rejected": False,
        "latex_generated": False,
    }


def compile_pdf() -> bool:
    """Copy LaTeX deps to output/ and compile resume.tex with xelatex."""
    # Copy dependencies
    for item in ["setting.cls", "Font"]:
        src = LATEX_DIR / item
        dst = OUTPUT_DIR / item
        if dst.exists():
            if dst.is_dir():
                shutil.rmtree(dst)
            else:
                dst.unlink()
        if src.is_dir():
            shutil.copytree(src, dst)
        else:
            shutil.copy(src, dst)

    # Run xelatex twice
    for _ in range(2):
        result = subprocess.run(
            ["xelatex", "-interaction=nonstopmode", "resume.tex"],
            cwd=OUTPUT_DIR,
            capture_output=True,
            text=True,
        )
        if "Output written on resume.pdf" not in result.stdout:
            # Try to find the error
            for line in result.stdout.split("\n"):
                if line.startswith("!"):
                    print(f"  LaTeX error: {line}")
            return False

    return True


async def main() -> None:
    load_config()

    resume_data = load_info_json()
    print("Loaded info.json:")
    for key, val in resume_data.items():
        if val and val != [] and val != {} and val != "":
            s = json.dumps(val, ensure_ascii=False)
            print(f"  {key}: {s[:80]}{'...' if len(s) > 80 else ''}")

    thread_id = str(uuid.uuid4())
    state = make_completed_state(thread_id, resume_data)

    graph = build_graph()
    config = {"configurable": {"thread_id": thread_id}}

    print("\nRunning generate_latex node...")
    result = await graph.ainvoke(state, config)

    print(f"Mode: {result.get('mode')}")
    print(f"latex_generated: {result.get('latex_generated')}")

    # Show generated file
    resume_tex = OUTPUT_DIR / "resume.tex"
    if resume_tex.exists():
        print(f"\n{'='*60}")
        print(f"Generated: resume.tex ({resume_tex.stat().st_size} bytes)")
        print(f"{'='*60}")
        print(resume_tex.read_text(encoding="utf-8"))

    # Compile
    print(f"\n{'='*60}")
    print("Compiling with xelatex...")
    if compile_pdf():
        pdf_path = OUTPUT_DIR / "resume.pdf"
        print(f"PDF generated: {pdf_path} ({pdf_path.stat().st_size} bytes)")
    else:
        print("PDF compilation failed, check output/resume.log")


if __name__ == "__main__":
    asyncio.run(main())
