from resume_state import ResumeState
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_openai import ChatOpenAI
from my_config import model_config

# 主 agent：负责检查已有信息，调度子 agent
MAIN_AGENT_PROMPT = """你是一名简历生成系统的调度员，负责协调各子 agent 完成简历生成任务。

你的职责：
1. 检查当前已收集的简历信息
2. 判断下一步应该调用哪个子 agent
3. 根据子 agent 的结果决定后续流程

调度规则：
- 如果简历信息不完整 → 调用「query_agent」继续收集
- 如果用户刚提供了新信息 → 调用「data_processing_agent」从历史对话中提取结构化数据存入到 state 中
- 如果信息已收集完整 → 调用「generate_agent」生成 LaTeX 简历
- 如果已拥有全部必要字段且已经生成了简历，返回 'end'

说明：
- 必要字段一定全部都要有信息，缺少就一直询问
- 可选字段中每一个字段都至少要询问一次

必要字段（缺少则不能生成简历）：
- 姓名 (name)
- 手机号 (phone) 与 邮箱 (email)
- 至少一段教育经历 (education)

可选字段（缺少也可以生成简历）：
- 工作经历 (experience)
- 项目经历 (projects)
- 专业技能 (skills)

判断逻辑：
1. 收到用户消息后，先判断是否包含简历相关信息
2. 如果包含 → 交给「data_processing_agent」提取，然后更新 resume
3. 如果不包含或信息仍不完整 → 交给「query_agent」继续引导
4. 当必要字段齐全且用户同意生成 → 交给「generate_agent」
5. 仅回复<action> next </action>。其中 next 仅为['data_processing_agent', 'query_agent', 'generate_agent', 'end']其中一个选项，代表下一步你的调度。回复 'end' 代表你认为所有工作已经完成。

当前简历状态：
{resume}

缺失字段：
{missing_fields}

上一次的对话:
{last_message}
"""

class Main_Agent:
    def __init__(self):
        pass

    def call_model(self, state:ResumeState):
        query_messages = state.get("query_messages", [])
        # 将用户最后一条信息放入
        last_user_msg = None
        last_user_msg_type = None
        for msg in reversed(query_messages):
            if isinstance(msg, HumanMessage):
                last_user_msg = msg.content
                last_user_msg_type = "HumanMessage"
                break
            elif isinstance(msg, AIMessage):
                last_user_msg_type = "AIMessage"

        print(f"\n[DEBUG Main Agent] State analysis:")
        print(f"  - Resume: {state.get('resume', {})}")
        print(f"  - Missing fields: {state.get('missing_fields', [])}")
        print(f"  - Query messages count: {len(query_messages)}")
        print(f"  - Last user message type: {last_user_msg_type}")
        print(f"  - Last user message content: {last_user_msg}")
        print(f"  - Current next_action in state: {state.get('next_action', 'N/A')}")

        messages = [
            SystemMessage(content=MAIN_AGENT_PROMPT.format(
                resume=state.get("resume", {}),
                missing_fields=state.get("missing_fields", []),
                last_message=last_user_msg or "无新消息"
        ))]

        model = ChatOpenAI(model=model_config['data_processing_model'])

        result = model.invoke(messages)
        print(f"[DEBUG Main Agent] Model raw response: {result.content}")
        action = self.get_action(result.content)
        print(f"[DEBUG Main Agent] Parsed action: {action}")

        return {"next_action": action}


    def get_action(self, message) -> str:
        import re

        message = re.sub(r'<action>\s*', '', message, flags=re.MULTILINE)
        message = re.sub(r'\s*</action>', '', message, flags=re.MULTILINE)
        print(message)

        return message

