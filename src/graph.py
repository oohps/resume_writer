from generate import Generate_Agent
from main_agent import Main_Agent
from data_processing import Data_Processing_Agent
from query import Query_Agent
from langgraph.graph import StateGraph, END
from resume_state import ResumeState
import API_KEY

class Agent:
    def __init__(self):
        self.main_agent = Main_Agent()
        self.query_agent = Query_Agent()
        self.generate_agent = Generate_Agent()
        self.data_process_agent = Data_Processing_Agent()

        graph = StateGraph(ResumeState)
        graph.add_node("main", self.main_agent.call_model)
        graph.add_node("query", self.query_agent.query)
        graph.add_node("data", self.data_process_agent.process_json)
        graph.add_node("generate", self.generate_agent.generate_resume)
        graph.add_conditional_edges(
            "main",
            self.exists_action,
            {
                "query_agent": "query",
                "generate_agent": "generate",
                "data_processing_agent": "data",
                "end": END
            }
        )
        graph.add_edge("query", "main")
        graph.add_edge("data", "main")
        graph.add_edge("generate", "main")
        graph.set_entry_point("main")
        self.graph = graph.compile()


    def exists_action(self, state: ResumeState):
        action = state.get("next_action", "query_agent")
        return action




