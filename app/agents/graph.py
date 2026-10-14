from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from app.agents.state import ResearchState
from app.agents.planner import planner_node
from app.agents.researcher import researcher_node
from app.agents.writer import writer_node


def dispatch_research(state: ResearchState) -> list[Send]:
    """将子问题分发给多个 Researcher。"""

    questions = state.get("sub_questions", [])

    if not questions:
        raise ValueError("Planner 没有生成有效的调研子问题")

    # 为每个子问题创建一个 Researcher 任务
    return [
        Send("researcher", {"research_question": question})
        for question in questions
    ]


def build_research_graph():
    """构建 Planner、Researcher 和 Writer 工作流。"""

    # 创建共享状态工作流
    workflow = StateGraph(ResearchState)

    # 注册三个节点
    workflow.add_node("planner", planner_node)
    workflow.add_node("researcher", researcher_node)
    workflow.add_node("writer", writer_node)

    # 工作流入口
    workflow.add_edge(START, "planner")

    # Planner 拆分任务，并行分发给 Researcher
    workflow.add_conditional_edges(
        "planner",
        dispatch_research,
    )

    # 等待并行 Researcher 完成后，生成最终报告
    workflow.add_edge("researcher", "writer")

    # Writer 完成后结束工作流
    workflow.add_edge("writer", END)

    # 编译并返回可执行工作流
    return workflow.compile()