from langgraph.graph import StateGraph,END, START
from langgraph.types import Send

from app.agents.planner import planner_node
from app.agents.researcher import researcher_node
from app.agents.state import ResearchState


def dispatch_research(state:ResearchState)->list[Send]:
    """将 Planner 拆分的子问题分发给多个 Researcher。"""

    # 获取 Planner 生成的子问题列表
    questions=state.get("sub_questions", [])

    if not questions:
        raise ValueError("Planner没有生成有效的调研子问题")

    # 每个 Send 创建一个独立的 Researcher 调用
    # LangGraph 会并行执行这些调用
    return [
        Send(
            "researcher",
            {"research_question": question},
        )
        for question in questions
    ]

def build_research_graph():
    """构建 Planner + 并行 Researcher 工作流。"""

    # 创建以 ResearchState 为共享状态的工作流
    workflow = StateGraph(ResearchState)

    #注册节点
    workflow.add_node("planner",planner_node)
    workflow.add_node("researcher",researcher_node)

    #工作流从Planner开始
    workflow.add_edge(START, "planner")

    #Planner执行完成后，动态分发并行调研任务
    workflow.add_conditional_edges(
        "planner",
        dispatch_research
    )

    #Researcher完成后结束本轮工作流
    workflow.add_edge("researcher", END)

    #compile()将图定义编译成可执行工作流
    return workflow.compile()
