from typing import Annotated, TypedDict


def merge_evidence(
    existing: list[dict[str, object]],
    new: list[dict[str, object]],
) -> list[dict[str, object]]:
    """合并证据，并按调研问题和来源链接去重。"""

    merged = {}

    # 先处理已有证据，再处理本次新增证据
    for item in [*existing, *new]:
        question = str(item.get("question", "")).strip()
        url = str(item.get("url", "")).strip().rstrip("/")

        # 同一问题、同一来源视为重复证据
        key = (question, url or str(item.get("title", "")))

        if key not in merged:
            # 首次出现的来源，复制并保存
            merged[key] = {
                **item,
                "evidence_points": list(
                    item.get("evidence_points", [])
                ),
            }
            continue

        # 相同来源再次出现时，合并不同的证据
        current = merged[key]
        points = current.get("evidence_points", [])
        new_points = item.get("evidence_points", [])

        # 记录已有证据的论断和原文，防止重复添加
        seen = {
            (
                str(point.get("claim", "")),
                str(point.get("evidence", "")),
            )
            for point in points
            if isinstance(point, dict)
        }

        for point in new_points:
            if not isinstance(point, dict):
                continue

            point_key = (
                str(point.get("claim", "")),
                str(point.get("evidence", "")),
            )

            if point_key not in seen:
                points.append(point)
                seen.add(point_key)

        current["evidence_points"] = points

        # 重新计算合并后的原文匹配情况
        found = sum(
            bool(point.get("quote_found", False))
            for point in points
        )

        current["verification"] = {
            "total": len(points),
            "found": found,
            "missing": len(points) - found,
        }

    return list(merged.values())


class ResearchState(TypedDict, total=False):
    """多 Agent 共享的调研状态。"""

    # 用户输入的调研主题
    topic: str

    # Planner 生成的报告大纲
    outline: list[str]

    # Planner 拆分出的子问题
    sub_questions: list[str]

    # 当前 Researcher 需要调研的子问题
    research_question: str

    # 多个 Researcher 的证据通过 merge_evidence 合并
    evidence: Annotated[list[dict[str, object]], merge_evidence]

    # Critic 发现的信息缺口
    missing_points: list[str]

    # Writer 生成的最终报告
    report: str

    # 当前补充调研的轮数
    revision_count: int

    citation_verification: dict