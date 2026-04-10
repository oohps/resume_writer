from graph import Agent
from resume_state import ResumeState

def main():
    # 初始化智能体和图
    agent = Agent()

    # 创建初始状态
    initial_state: ResumeState = {
        "query_messages": [],
        "full_messages": [],
        "resume": {},  # 或从 example.json 加载
        "next_action": "query_agent",  # 初始动作
        "extracted": None,
        "missing_fields": ["name", "phone", "email", "education"],
        "is_complete": False,
        "resume_markdown": "",
        "is_generate": False,
        "expect_information": None
    }

    print("=== 简历生成系统启动 ===")
    print("请输入 '退出' 结束对话")
    print("-" * 40)

    # 运行图工作流
    try:
        final_state = agent.graph.invoke(initial_state)
        print(f"\n最终状态: {final_state}")
    except Exception as e:
        print(f"运行错误: {e}")

if __name__ == "__main__":
    main()
