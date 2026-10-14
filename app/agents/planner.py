import json

from pydantic import BaseModel, Field

from app.agents.state import ResearchState
from app.services.llm import get_chat_model


class PlannerOutput(BaseModel):
    """Planner 的结构化输出格式。"""

    # 调研报告大纲，要求包含 3～6 个章节
    outline: list[str] = Field(
        min_length=3,
        max_length=6,
        description="调研报告的章节大纲"
    )

    # 拆分后的子问题，要求包含 3～5 个
    sub_questions: list[str] = Field(
        min_length=3,
        max_length=5,
        description="可以分别开展调研的子问题"
    )

async def planner_node(state:ResearchState)->dict:
    """根据调研主题生成大纲和子问题。"""

    # 获取用户输入的调研主题
    topic=state.get("topic", "").strip()

    if not topic:
        return {"error": "调研主题不能为空"}

    # 获取输出格式的 JSON Schema，明确要求模型返回的结构
    schema=json.dumps(
        PlannerOutput.model_json_schema(),
        ensure_ascii=False
    )

    # 配置模型按照指定的数据结构输出
    model=get_chat_model().with_structured_output(
        PlannerOutput,
        method="json_mode"
    )

    # 构造 Planner 的提示词
    prompt = f"""
    你是一名专业的深度调研规划员。

    请针对给定主题：
    1. 制定逻辑清晰、覆盖全面的报告大纲。
    2. 将主题拆分为 3～5 个相对独立的子问题。
    3. 子问题应覆盖主题的不同方面，尽量避免重复。
    4. 子问题应具体、可搜索、可验证。

    调研主题：{topic}

    请按照以下 JSON Schema 返回结果：
    {schema}
    """

    # 异步调用大模型，生成规划结果
    result = await model.ainvoke(prompt)

    # 返回本次节点更新的状态字段
    return {
        "outline": result.outline,
        "sub_questions": result.sub_questions,
        "missing_points": [],
        "revision_count": 0,
    }