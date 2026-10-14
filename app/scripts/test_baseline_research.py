import asyncio
from time import perf_counter

from app.services.baseline_research import run_baseline_research


async def main():
    """测试单 Agent 基线调研流程。"""

    # 记录开始时间，用于计算总耗时
    start_time = perf_counter()

    try:
        # 执行调研：搜索网页、生成摘要、整理报告
        result = await run_baseline_research(
            query="LangGraph 的核心机制及其应用场景",
            max_results=3,
            max_pages=2,
        )

        # 计算本次调研的总耗时
        elapsed = perf_counter() - start_time

        # 输出调研报告
        print("\n========== 调研报告 ==========\n")
        print(result["report"])

        # 输出引用来源
        print("\n========== 参考来源 ==========")
        for index, source in enumerate(result["sources"], start=1):
            print(f"[S{index}] {source['title']}")
            print(f"链接：{source['url']}")

        # 输出本次运行的基础指标
        print(f"\n成功处理的来源数：{len(result['sources'])}")
        print(f"总耗时：{elapsed:.2f} 秒")

    except Exception as exc:
        print(f"调研失败：{type(exc).__name__}: {exc}")


if __name__ == "__main__":
    # 启动异步测试流程
    asyncio.run(main())