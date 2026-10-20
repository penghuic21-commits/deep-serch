import json
from pathlib import Path


# 定位项目根目录下的评测集文件
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = PROJECT_ROOT / "data" / "evaluation_cases.json"


def main():
    """检查评测集的数据格式。"""

    if not DATA_FILE.exists():
        raise FileNotFoundError(f"评测集文件不存在：{DATA_FILE}")

    with DATA_FILE.open("r", encoding="utf-8") as file:
        cases = json.load(file)

    if not isinstance(cases, list) or not cases:
        raise ValueError("评测集必须是非空列表")

    seen_ids = set()

    for case in cases:
        # 检查必需字段
        if not all(key in case for key in ("id", "topic", "expected_points")):
            raise ValueError(f"评测用例缺少必需字段：{case}")

        case_id = case["id"]
        topic = case["topic"]
        points = case["expected_points"]

        if not isinstance(case_id, str) or not case_id.strip():
            raise ValueError("评测用例 id 必须是非空字符串")

        if case_id in seen_ids:
            raise ValueError(f"存在重复的评测用例 id：{case_id}")

        seen_ids.add(case_id)

        if not isinstance(topic, str) or not topic.strip():
            raise ValueError(f"{case_id} 的 topic 不能为空")

        if (
            not isinstance(points, list)
            or not points
            or not all(isinstance(p, str) and p.strip() for p in points)
        ):
            raise ValueError(f"{case_id} 的 expected_points 必须是非空字符串列表")

    print(f"评测集格式校验通过，共 {len(cases)} 个用例")


if __name__ == "__main__":
    main()