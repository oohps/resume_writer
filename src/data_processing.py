from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from resume_state import ResumeState
from langchain_openai import ChatOpenAI
from my_config import model_config
from query import Query_Agent

# 处理数据 agent：从对话内容中提取关键信息，转化为 JSON
DATA_PROCESSING_PROMPT = """你是一名信息提取助手，负责从用户与助手的对话中提取简历相关的结构化信息。

规则：
1. 只提取用户消息中**明确提到**的信息，不要推断或编造
2. 如果某个字段用户没有提到，返回 null
3. 如果用户提供了多项（如多段工作经历），返回列表
4. 只输出合法 JSON，不要包含任何解释文字
5. 输出代表**本轮新提取的信息**，不是完整简历

JSON 格式：
{{
    "name": string | null,
    "email": string | null,
    "phone": string | null,
    "education": [{{
        "school": string | null,
        "degree": string | null,
        "major": string | null,
        "start_year": string | null,
        "end_year": string | null,
        "description": string | null,
        "GPA": float | null
    }}] | null,
    "experience": [{{
        "company": string | null,
        "position": string | null,
        "start_date": string | null,
        "end_date": string | null,
        "description": string | null
    }}] | null,
    "projects": [{{
        "name": string | null,
        "description": string | null,
        "tech_stack": [string] | null,
        "link": string | null
    }}] | null,
    "skills": [string] | null
}}

对话记录：
{conversation}
"""

class Data_Processing_Agent:
    def __init__(self):
        pass

    ## 从对话中获取 json 数据
    def get_json(self, state:ResumeState):
        conversation = self.get_conversation(state)

        # 存入信息
        messages = [
            SystemMessage(content=DATA_PROCESSING_PROMPT.format(conversation=conversation)),
        ]

        model = ChatOpenAI(model = model_config['data_processing_model'])

        result = model.invoke(messages)
        json_data = result.content

        return json_data

    # 将 state 中的对话转化为字符串
    def get_conversation(self, state:ResumeState) -> str:
        messages = state["query_messages"]
        total_messages = len(messages)
        print(f"[DEBUG] 对话历史总消息数: {total_messages}")

        # 只处理最近的两条消息（一轮对话）以避免重复提取
        if total_messages >= 2:
            recent_messages = messages[-2:]
            print(f"[DEBUG] 只处理最近 {len(recent_messages)} 条消息")
        else:
            recent_messages = messages
            print(f"[DEBUG] 处理所有 {len(recent_messages)} 条消息")

        conversation = ''
        # 从messages 中提取 content
        for message in recent_messages:
            # AI 信息处理为问
            if type(message) is AIMessage:
                conversation = conversation + f"\nQuery:{message.content}"
            elif type(message) is HumanMessage:
                conversation = conversation + f"\nAsk:{message.content}"
            else:
                print("illegal message, error: data_processing")

        print(f"[DEBUG] 提取的对话文本: {conversation}")
        return conversation

    # 处理获得的 json 数据，
    def process_json(self, state:ResumeState):
        import json
        import re

        print(f"\n[DEBUG Data Processing] Starting process_json")
        print(f"[DEBUG Data Processing] Conversation history length: {len(state.get('query_messages', []))}")

        # 获取模型返回的 JSON 数据
        json_data = self.get_json(state)
        print(f"[DEBUG Data Processing] Raw JSON extracted: {json_data}")

        # 清理可能的 markdown 代码块标记
        # 移除 ```json 和 ``` 标记
        json_data = re.sub(r'^```json\s*', '', json_data, flags=re.MULTILINE)
        json_data = re.sub(r'\s*```$', '', json_data, flags=re.MULTILINE)

        try:
            # 解析 JSON
            extracted_data = json.loads(json_data)
            print(f"[DEBUG Data Processing] Parsed extracted_data: {extracted_data}")
        except json.JSONDecodeError as e:
            print(f"JSON 解析错误: {e}")
            print(f"原始内容: {json_data}")
            return

        # 存储提取的数据到 state
        state["extracted"] = extracted_data

        # 合并到简历数据中
        resume = state.get("resume", {})
        if not resume:
            resume = {}
        print(f"[DEBUG Data Processing] Existing resume before merge: {resume}")

        # 合并标量字段
        scalar_fields = ["name", "phone", "email"]
        for field in scalar_fields:
            if field in extracted_data and extracted_data[field] is not None:
                resume[field] = extracted_data[field]

        # 合并列表字段
        list_fields = ["education", "experience", "projects", "skills"]
        for field in list_fields:
            if field in extracted_data:
                if extracted_data[field] is None:
                    # null 表示本轮未提取，不更新
                    continue
                elif isinstance(extracted_data[field], list):
                    # 如果是列表，合并到现有数据
                    if field not in resume:
                        resume[field] = []
                    # 过滤掉 None 项
                    new_items = [item for item in extracted_data[field] if item is not None]
                    # 去重：避免重复添加相同信息
                    if new_items:
                        deduplicated_items = self._deduplicate_items(field, resume[field], new_items)
                        if deduplicated_items:
                            print(f"[DEBUG] 添加 {len(deduplicated_items)} 个去重后的 {field} 项（跳过了 {len(new_items) - len(deduplicated_items)} 个重复项）")
                            resume[field].extend(deduplicated_items)
                        else:
                            print(f"[DEBUG] 所有 {field} 项都是重复的，跳过添加")
                    else:
                        print(f"[DEBUG] 没有有效的 {field} 项可添加")
                else:
                    # 如果不是列表也不是 null，忽略
                    print(f"警告: {field} 字段不是列表类型: {extracted_data[field]}")


        # 计算新的缺失字段
        updated_missing_fields = self._update_missing_fields(state)
        print(f"[DEBUG Data Processing] 更新后的缺失字段: {updated_missing_fields}")

        return {'resume': resume, 'missing_fields': updated_missing_fields}

    def _deduplicate_items(self, field: str, existing_items: list, new_items: list) -> list:
        """去重列表项，避免重复添加相同信息"""
        if not new_items:
            return []

        deduplicated = []
        for new_item in new_items:
            # 检查是否与现有项重复
            is_duplicate = False
            for existing_item in existing_items:
                if self._items_equal(field, existing_item, new_item):
                    is_duplicate = True
                    print(f"[DEBUG] 跳过重复的 {field} 项: {new_item}")
                    break

            if not is_duplicate:
                deduplicated.append(new_item)

        return deduplicated

    def _items_equal(self, field: str, item1: dict, item2: dict) -> bool:
        """比较两个项是否相同（基于关键字段）"""
        if field == "education":
            # 教育经历：学校、学位、开始年份相同则视为相同
            key_fields = ["school", "degree", "start_year"]
        elif field == "experience":
            # 工作经历：公司、职位、开始时间相同
            key_fields = ["company", "position", "start_date"]
        elif field == "projects":
            # 项目经历：项目名称相同
            key_fields = ["name"]
        elif field == "skills":
            # 技能：技能名称相同（字符串比较）
            return item1 == item2
        else:
            # 默认比较所有字段
            return item1 == item2

        # 检查关键字段是否都相等（处理 None 值）
        for key in key_fields:
            val1 = item1.get(key)
            val2 = item2.get(key)
            if val1 is None and val2 is None:
                continue
            if val1 is None or val2 is None:
                return False
            if str(val1).strip() != str(val2).strip():
                return False

        return True

    def _update_missing_fields(self, state: ResumeState) -> list:
        """计算并返回新的缺失字段列表"""
        resume = state.get("resume", {})

        # 所有可能的字段
        all_fields = ["name", "phone", "email", "education", "experience", "projects", "skills"]

        # 重新计算缺失字段
        new_missing = []
        for field in all_fields:
            if field in resume:
                value = resume[field]
                if field in ["education", "experience", "projects", "skills"]:
                    # 列表字段：如果为空列表，则视为缺失
                    if not value:
                        new_missing.append(field)
                elif field in ["name", "phone", "email"]:
                    # 标量字段：如果为 None 或空字符串，则视为缺失
                    if not value:
                        new_missing.append(field)
            else:
                # 字段不存在于 resume 中
                new_missing.append(field)

        return new_missing

