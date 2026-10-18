from langgraph.graph import END, START, StateGraph
from langgraph.types import Send
from app.agents.citation_verifier import verify_citations
from app.agents.state import ResearchState
from app.agents.planner import planner_node
from app.agents.researcher import researcher_node
from app.agents.critic import critic_node
from app.agents.writer import writer_node


# 最多允许补充调研 2 轮，防止无限循环
MAX_REVISION_ROUNDS = 2


def dispatch_research(state: ResearchState) -> list[Send]:
    """将 Planner 拆分的子问题分发给多个 Researcher。"""

    questions = state.get("sub_questions", [])

    if not questions:
        raise ValueError("Planner 没有生成有效的调研子问题")

    # 每个子问题创建一个独立的 Researcher 任务
    return [
        Send("researcher", {"research_question": question})
        for question in questions
    ]


def route_after_critic(state: ResearchState) -> str:
    """根据 Critic 的检查结果决定下一步。"""

    missing_points = state.get("missing_points", [])
    revision_count = state.get("revision_count", 0)

    # 没有证据缺口，或者已经达到补充调研上限，进入报告生成
    if not missing_points or revision_count >= MAX_REVISION_ROUNDS:
        return "writer"

    # 仍然存在证据缺口，进入补充调研阶段
    return "prepare_revision"


def prepare_revision_node(state: ResearchState) -> dict:
    """记录一次新的补充调研轮次。"""

    # 记录已开始的补充调研轮次
    current_count = state.get("revision_count", 0)

    return {
        "revision_count": current_count + 1
    }


def dispatch_missing_questions(state: ResearchState) -> list[Send]:
    """仅将证据不足的子问题重新分发给 Researcher。"""

    missing_points = state.get("missing_points", [])

    if not missing_points:
        raise ValueError("没有需要补充调研的子问题")

    return [
        Send("researcher", {"research_question": question})
        for question in missing_points
    ]

async def citation_verifier_node(state:ResearchState)->dict:
    """校验最终报告中的引用是否得到证据支持"""

    result =await verify_citations(
        report=state["report"],
        evidence=state["evidence"],
    )

    # 将校验结果转换为字典，便于存入工作流状态
    verification = result.model_dump()

    print(
        f"引用校验完成：通过={result.passed}，"
        f"问题数量={len(result.issues)}"
    )

    return {"citation_verification": verification}

def build_research_graph(checkpointer=None):
    """构建包含补充调研循环的多 Agent 工作流。"""

    workflow = StateGraph(ResearchState)

    # 注册工作流节点
    workflow.add_node("planner", planner_node)
    workflow.add_node("researcher", researcher_node)
    workflow.add_node("critic", critic_node)
    workflow.add_node("prepare_revision", prepare_revision_node)
    workflow.add_node("writer", writer_node)
    workflow.add_node(
        "citation_verifier",
        citation_verifier_node,
    )

    # 工作流入口：规划调研任务
    workflow.add_edge(START, "planner")

    # Planner 完成后，并行启动多个 Researcher
    workflow.add_conditional_edges(
        "planner",
        dispatch_research,
    )

    # 所有 Researcher 完成后，检查证据覆盖情况
    workflow.add_edge("researcher", "critic")

    # Critic 决定继续补充调研，还是生成报告
    workflow.add_conditional_edges(
        "critic",
        route_after_critic,
        {
            "prepare_revision": "prepare_revision",
            "writer": "writer",
        },
    )

    # 记录补充调研轮次，然后重新分发缺口问题
    workflow.add_conditional_edges(
        "prepare_revision",
        dispatch_missing_questions,
    )

    workflow.add_edge("writer", "citation_verifier")
    workflow.add_edge("citation_verifier", END)

    return workflow.compile(checkpointer=checkpointer)