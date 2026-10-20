import argparse
import asyncio

from app.core.task_store import get_task

def calculate_citation_accuracy(
    total_claims: int,
    supported_claims: int,
) -> float | None:
    """计算引用准确率；没有可评估的论断时返回 None。"""

    if total_claims < 0 or supported_claims < 0:
        raise ValueError("论断数量不能为负数")

    if supported_claims > total_claims:
        raise ValueError("得到支持的论断数量不能超过论断总数")

    # 没有可评估的论断时，准确率无法计算
    if total_claims == 0:
        return None

    return supported_claims / total_claims

def evaluate_verification_result(verification: dict) -> dict:
    """读取引用校验结果，计算引用准确率。"""

    # 检查必要字段，避免使用不完整的数据计算指标
    required_fields = {"total_claims", "supported_claims"}
    if not required_fields.issubset(verification):
        raise ValueError("引用校验结果缺少必要的计数字段")

    total = verification["total_claims"]
    supported = verification["supported_claims"]

    # 校验未能执行时，准确率应视为无法计算
    error = verification.get("verification_error")
    accuracy = (
        None
        if error
        else calculate_citation_accuracy(total, supported)
    )

    return {
        "total_claims": total,
        "supported_claims": supported,
        "citation_accuracy": accuracy,
        "verification_error": error,
    }

async def evaluate_task(thread_id: str):
    """读取数据库中的调研任务，计算引用准确率。"""

    # 根据任务 ID 查询数据库
    task = await get_task(thread_id)

    if task is None:
        raise ValueError(f"未找到调研任务：{thread_id}")

    # 获取保存的引用校验结果
    verification = task.get("citation_verification")

    if verification is None:
        raise ValueError("该任务没有保存引用校验结果")

    # 计算引用准确率
    result = evaluate_verification_result(verification)

    print(f"任务 ID：{thread_id}")
    print(f"检查论断数：{result['total_claims']}")
    print(f"得到支持的论断数：{result['supported_claims']}")

    if result["citation_accuracy"] is None:
        print("引用准确率：无法计算")
        if result["verification_error"]:
            print(f"原因：{result['verification_error']}")
    else:
        print(f"引用准确率：{result['citation_accuracy']:.1%}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="评估调研任务的引用准确率")
    parser.add_argument("thread_id", help="调研任务 ID")
    args = parser.parse_args()

    asyncio.run(evaluate_task(args.thread_id))