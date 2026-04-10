from langchain_core.messages import SystemMessage, HumanMessage
from langchain.chat_models import init_chat_model
from resume_state import ResumeState
from my_config import model_config

# 问答 agent：通过与用户对话，收集简历所需信息
QA_PROMPT = """你是一名专业的简历助手，正在通过友好的对话帮助用户收集简历信息。

你的任务：
- 根据当前已收集的信息和缺失字段，主动引导用户提供缺失的内容
- 用自然、友好的方式提问，不要像填表一样机械地逐项询问
- 每次提问聚焦 1-2 个相关领域，不要一次问太多
- 如果用户主动提供了其他信息，也要接受，不要死板地只追问当前缺失项

提问策略（按优先级）：
1. 基本信息：姓名、邮箱、手机号
2. 教育经历：学校、学位、专业、时间
3. 工作/实习经历：公司、职位、时间、工作内容
4. 项目经历：项目名称、描述、技术栈、链接
5. 专业技能：编程语言、框架、工具等

注意事项：
- 用中文与用户对话
- 如果用户说"没有"或"跳过"，尊重用户选择，不再追问该项
- 不要编造或假设用户没有提到的信息
- 当用户提供了某项经历时，可以追问细节（如工作成果、使用的技术等）
- 当所有必要信息都收集完毕时，告知用户可以生成简历了

当前已收集的简历信息：
{resume}

缺失字段：
{missing_fields}
"""

class Query_Agent:
    def __init__(self):
        self.model = init_chat_model(model=model_config['query_model'])


    def query(self, state:ResumeState):

        resume = state.get("resume", {})
        missing_fields = state.get("missing_fields", [])
        messages = state.get("query_messages", [])

        # 存入信息
        full_messages = [
            SystemMessage(content=QA_PROMPT.format(resume=resume, missing_fields=missing_fields)),
        ] + messages

        # 一轮对话
        ai_message = self.model.invoke(full_messages)
        print(f"\nAI: {ai_message.content}")
        human_input = input("\nUser:")
        print("\n------------------")
        human_message = HumanMessage(content=human_input)

        # 更新对话历史
        query_messages = messages + [ai_message] + [human_message]
        print(f"[DEBUG Query Agent] Updated conversation history length: {len(query_messages)}")

        return {"query_messages": query_messages}


