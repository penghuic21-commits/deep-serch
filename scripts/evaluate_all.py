import argparse
import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

# 将项目根目录添加到 Python 模块搜索路径
PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.core.task_store import get_task
from evaluate_coverage import calculate_coverage
from evaluate_citation_accuracy import evaluate_verification_result
from evaluate_duration import calculate_duration_seconds
DATA_FILE = PROJECT_ROOT / "data" / "evaluation_cases.json"


def load_evaluation_case(case_id: str) -> dict:
    """根据评测用例 ID 获取对应的评测标准。"""

    with DATA_FILE.open("r", encoding="utf-8") as file:
        cases = json.load(file)

    case = next(
        (item for item in cases if item["id"] == case_id),
        None,
    )

    if case is None:
        raise ValueError(f"未找到评测用例：{case_id}")

    return case


def calculate_estimated_cost(
    input_tokens: int,
    output_tokens: int,
    input_price_per_million: float = 0.30,
    output_price_per_million: float = 1.20,
) -> float:
    """估算模型调用成本，单位为美元。"""
    if input_tokens < 0 or output_tokens < 0:
        raise ValueError("Token 数量不能为负数")

    input_cost = input_tokens / 1_000_000 * input_price_per_million
    output_cost = output_tokens / 1_000_000 * output_price_per_million

    return round(input_cost + output_cost, 8)

def evaluate_task_metrics(task: dict, case: dict) -> dict:
    """整合计算一份调研报告的各项评测指标。"""

    report = task.get("report")

    if not report:
        raise ValueError("任务没有可供评估的调研报告")

    # 1. 计算报告覆盖度
    coverage = calculate_coverage(
        report,
        case["expected_points"],
        case.get("point_aliases", {}),
    )

    # 2. 计算引用准确率
    verification = task.get("citation_verification")

    citation_result = (
        evaluate_verification_result(verification)
        if verification is not None
        else None
    )

    # 3. 计算任务耗时
    started_at = task.get("created_at")
    finished_at = task.get("updated_at")
    duration = None

    if isinstance(started_at, datetime) and isinstance(
        finished_at, datetime
    ):
        duration = calculate_duration_seconds(
            started_at,
            finished_at,
        )

    # 4. 计算模型调用成本
    token_usage = task.get("token_usage")

    cost = None
    if token_usage is not None:
        cost = calculate_estimated_cost(
            input_tokens=token_usage.get("input_tokens", 0),
            output_tokens=token_usage.get("output_tokens", 0),
        )

    return {
        "thread_id": task["thread_id"],
        "topic": case["topic"],
        "coverage": coverage,
        "citation_accuracy": citation_result,
        "duration_seconds": duration,
        "token_usage": token_usage,
        "estimated_model_cost_usd": cost,
    }


def print_evaluation_result(result: dict) -> None:
    """统一输出评测报告。"""

    coverage = result["coverage"]

    print(f"\n调研主题：{result['topic']}")
    print(f"任务 ID：{result['thread_id']}")

    print("\n一、报告覆盖度")
    print(
        f"关键词匹配覆盖率："
        f"{coverage['covered_count']}/{coverage['total_count']} "
        f"= {coverage['coverage']:.1%}"
    )

    print("\n二、引用准确率")
    citation = result["citation_accuracy"]

    if citation is None:
        print("暂无引用校验结果，无法计算")
    elif citation["citation_accuracy"] is None:
        print("无法计算")
        if citation["verification_error"]:
            print(f"原因：{citation['verification_error']}")
    else:
        print(
            f"{citation['supported_claims']}/"
            f"{citation['total_claims']} "
            f"= {citation['citation_accuracy']:.1%}"
        )

    print("\n三、任务耗时")
    duration = result["duration_seconds"]

    if duration is None:
        print("缺少有效的开始或结束时间，无法计算")
    else:
        print(f"{duration:.3f} 秒")

    print("\n四、模型调用成本")
    token_usage = result["token_usage"]

    if token_usage is None:
        print("没有保存 Token 用量，无法估算")
    else:
        print(f"输入 Token：{token_usage.get('input_tokens', 0)}")
        print(f"输出 Token：{token_usage.get('output_tokens', 0)}")
        print(f"总 Token：{token_usage.get('total_tokens', 0)}")

        cost = result["estimated_model_cost_usd"]
        print(f"估算模型调用成本：${cost:.6f}")

    print("\n注意：覆盖度使用关键词匹配，模型成本是估算值，不代表实际账单。")


async def main():
    parser = argparse.ArgumentParser(description="Deep Research 统一评测工具")
    parser.add_argument("case_id", help="评测用例 ID")
    parser.add_argument("thread_id", help="已完成调研任务的 ID")
    args = parser.parse_args()

    # 从 PostgreSQL 读取真实任务结果
    task = await get_task(args.thread_id)

    if task is None:
        raise ValueError(f"未找到调研任务：{args.thread_id}")

    if task.get("status") != "completed":
        raise ValueError("只能评估已经完成的调研任务")

    case = load_evaluation_case(args.case_id)
    result = evaluate_task_metrics(task, case)

    print_evaluation_result(result)


if __name__ == "__main__":
    asyncio.run(main())