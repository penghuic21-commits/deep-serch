from operator import add
from typing import Annotated, TypedDict


class ResearchState(TypedDict, total=False):
    """多 Agent 共享的调研状态。"""

    # 用户输入的调研主题
    topic: str

    # Planner 生成的报告大纲
    outline: list[str]

    # Planner 拆分出的子问题
    sub_questions: list[str]

    # 各个 Researcher 收集的证据
    # operator.add 用于将并行节点返回的证据列表合并
    evidence: Annotated[list[dict[str, object]], add]

    # Critic 检查出的信息缺口
    missing_points: list[str]

    # Writer 最终生成的调研报告
    report: str

    # 当前补充调研的轮数
    revision_count: int

    # 当前 Researcher 需要调研的子问题
    research_question: str