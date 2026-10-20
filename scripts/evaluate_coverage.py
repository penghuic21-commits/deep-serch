import argparse
import json
import re
from pathlib import Path

# 定位项目根目录
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = PROJECT_ROOT / "data" / "evaluation_cases.json"


def normalize_text(text: str) -> str:
    """统一文本格式，减少大小写和空白差异的影响。"""
    return re.sub(r"\s+", "", text.casefold())


def calculate_coverage(
    report: str,
    expected_points: list[str],
    point_aliases: dict[str, list[str]] | None = None,
) -> dict:
    """计算报告覆盖度，支持同义表达匹配。"""

    if not expected_points:
        raise ValueError("预期要点不能为空")

    normalized_report = normalize_text(report)
    point_aliases = point_aliases or {}

    covered = []
    missing = []

    for point in expected_points:
        # 如果配置了同义表达，就匹配所有候选表达
        aliases = point_aliases.get(point, [point])

        matched = any(
            normalize_text(alias) in normalized_report
            for alias in aliases
            if alias.strip()
        )

        if matched:
            covered.append(point)
        else:
            missing.append(point)

    return {
        "coverage": len(covered) / len(expected_points),
        "covered_count": len(covered),
        "total_count": len(expected_points),
        "covered_points": covered,
        "missing_points": missing,
    }


def main():
    parser = argparse.ArgumentParser(description="计算调研报告覆盖度")
    parser.add_argument("case_id", help="评测用例 ID")
    parser.add_argument("report_file", help="待评估的报告文本文件路径")
    args = parser.parse_args()

    # 读取评测集
    with DATA_FILE.open("r", encoding="utf-8") as file:
        cases = json.load(file)

    case = next(
        (item for item in cases if item["id"] == args.case_id),
        None,
    )

    if case is None:
        raise ValueError(f"没有找到评测用例：{args.case_id}")

    # 读取待评估的报告
    report_path = Path(args.report_file)
    if not report_path.is_absolute():
        report_path = PROJECT_ROOT / report_path

    report = report_path.read_text(encoding="utf-8")

    result = calculate_coverage(
        report,
        case["expected_points"],
        case.get("point_aliases", {}),
    )

    print(f"评测用例：{case['id']}")
    print(f"调研主题：{case['topic']}")
    # 明确当前指标的适用范围，避免将关键词匹配误认为语义判断
    print("评估方法：关键词与同义表达匹配（启发式评估）")
    print(
        f"关键词匹配覆盖率：{result['covered_count']}/{result['total_count']} "
        f"= {result['coverage']:.1%}"
    )

    print("\n已覆盖要点：")
    for point in result["covered_points"]:
        print(f"  [命中] {point}")

    print("\n未覆盖要点：")
    for point in result["missing_points"]:
        print(f"  [未命中] {point}")


if __name__ == "__main__":
    main()