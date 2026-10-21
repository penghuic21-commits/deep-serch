import json

from pydantic import BaseModel, Field

from app.agents.state import ResearchState
from app.services.llm import get_chat_model


class CriticOutput(BaseModel):
    """Critic 的结构化检查结果。"""

    # 返回证据不足的子问题序号，从 1 开始
    missing_indices: list[int] = Field(
        description="证据不足的子问题序号；如果全部得到充分支持，返回空列表"
    )

async def critic_node(state: ResearchState) -> dict:
    """检查各个调研子问题的证据覆盖情况。"""

    # 获取需要检查的子问题和 Researcher 收集的证据
    questions = state.get("sub_questions", [])
    evidence_list = state.get("evidence", [])

    if not questions:
        raise ValueError("没有可供检查的调研子问题")

    # 没有任何证据时，直接标记所有问题
    if not evidence_list:
        return {"missing_points": questions}

    # 整理所有通过原文匹配的证据
    evidence_data = []

    for item in evidence_list:
        verified_points = [
            {
                "claim": point.get("claim", ""),
                "evidence": point.get("evidence", ""),
            }
            for point in item.get("evidence_points", [])
            if point.get("quote_found", False)
        ]

        evidence_data.append({
            "question": item.get("question", ""),
            "title": item.get("title", ""),
            "summary": item.get("summary", ""),
            "verified_evidence": verified_points,
        })

    # 注意：以下逻辑必须在循环结束后执行
    questions_text = json.dumps(questions, ensure_ascii=False)
    evidence_text = json.dumps(evidence_data, ensure_ascii=False)

    # 配置模型按照 Pydantic 数据结构输出 JSON
    model = get_chat_model().with_structured_output(
        CriticOutput,
        method="json_mode",
    )

    prompt = f"""
    你是一名严谨的深度调研质量审核员。

    请检查以下调研子问题是否得到现有证据的充分支持。

    调研子问题：
    {questions_text}

    现有调研证据：
    {evidence_text}

    审核要求：
    1. 逐个检查子问题是否有相关且足够的证据。
    2. 证据不足、缺少关键事实或与问题无关时，应考虑标记为不足。
    3. 不要仅凭关键词不匹配就认定证据不足。
    4. 不要因为证据通过原文匹配，就认为它必然支持对应论断。
    5. 返回证据不足的子问题序号，从 1 开始。
    6. 如果所有问题都有充分证据，返回空列表。
    7. 不要返回超出子问题范围的序号。

    输出要求：
    请返回合法的 json 对象。
    对象中的 missing_indices 字段必须是整数数组。
    只输出 JSON，不要输出 Markdown 或其他解释文字。
    """

    # 调用大模型执行质量检查
    result = await model.ainvoke(prompt)

    # 将模型返回的序号转换回原始子问题
    missing_indices = set(result.missing_indices)

    missing_points = [
        question
        for index, question in enumerate(questions, start=1)
        if index in missing_indices
    ]

    return {"missing_points": missing_points}