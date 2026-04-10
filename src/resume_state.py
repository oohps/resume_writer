from typing import TypedDict, Annotated, List, Optional
from pydantic import BaseModel
from langchain_core.messages import AnyMessage


# 教育经历
class Education(BaseModel):
    school: Optional[str] = None
    degree: Optional[str] = None
    major: Optional[str] = None
    start_year: Optional[str] = None
    end_year: Optional[str] = None
    description: Optional[str] = None
    GPA: Optional[float] = 0.0

class Experience(BaseModel):
    company: Optional[str] = None
    position: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    description: Optional[str] = None

class Project(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    tech_stack: Optional[List[str]] = None
    link: Optional[str] = None



# 存储简历所需要的状态
class Resume(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None

    education: List[Education] = []
    experience: List[Experience] = []
    projects: List[Project] = []

    skills:  List[str] = []


class ResumeState(TypedDict):
    # 对话历史
    query_messages: List[AnyMessage]

    # 整个流程的对话历史
    full_messages: List[AnyMessage]

    # 当前完整简历 JSON
    resume: dict

    # 下一步
    next_action: str

    # LLM 本轮提取的信息
    extracted: Optional[dict]

    # 缺失字段
    missing_fields: List[str]

    # 是否完成
    is_complete: bool

    # 最终生成的简历
    resume_markdown: str

    # 是否已经生成简历
    is_generate: bool

    # 希望询问的内容
    expect_information: Optional[dict]

