import re


def normalize_text(text:str)-> str:
    """统一空白字符，减少换行和多余空格造成的匹配失败。"""
    return re.sub(r"\s+", " ", text).strip()

def verify_evidence(summary: dict, source_content: str) -> dict:
    """检查摘要中的证据是否真实存在于网页原文。"""

    # 统一原文中的空格和换行
    normalized_content = normalize_text(source_content)

    checked_points = []

    for point in summary.get("evidence_points", []):
        # 获取并规范化证据文本
        evidence = normalize_text(point.get("evidence", ""))

        # 检查证据是否存在于原文中
        quote_found = bool(evidence) and evidence in normalized_content

        # 保存证据及校验结果
        checked_points.append({
            **point,
            "quote_found": quote_found,
        })

    # 统计通过校验的证据数量
    total = len(checked_points)
    found_count = sum(
        point["quote_found"] for point in checked_points
    )

    # 返回校验结果，包含 found、missing 两个统计字段
    return {
        **summary,
        "evidence_points": checked_points,
        "verification": {
            "total": total,
            "found": found_count,
            "missing": total - found_count,
        },
    }

