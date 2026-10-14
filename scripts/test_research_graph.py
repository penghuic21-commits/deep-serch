import asyncio
from time import perf_counter

from app.agents.graph import build_research_graph


async def main():
    """测试完整的多 Agent 调研工作流。"""

    # 记录开始时间，用于计算任务耗时
    start_time = perf_counter()

    try:
        # 创建 LangGraph 工作流
        graph = build_research_graph()

        # 输入调研主题，启动整个工作流
        result = await graph.ainvoke({
            "topic": "LangGraph 的核心机制及应用场景"
        })

        # 展示 Planner 生成的大纲
        print("\n========== 调研大纲 ==========")
        for index, section in enumerate(
            result.get("outline", []), start=1
        ):
            print(f"{index}. {section}")

        # 展示 Planner 拆分的子问题
        print("\n========== 调研子问题 ==========")
        for index, question in enumerate(
            result.get("sub_questions", []), start=1
        ):
            print(f"{index}. {question}")

        # 展示 Researcher 收集到的证据数量
        evidence = result.get("evidence", [])
        print(f"\n收集到 {len(evidence)} 条证据")

        # 展示 Writer 生成的最终报告
        report = result.get("report", "")

        print("\n========== 最终调研报告 ==========")
        if report:
            print(report)
        else:
            print("报告为空，请检查 Writer 节点")

        # 计算总耗时
        elapsed = perf_counter() - start_time
        print(f"\n本次调研耗时：{elapsed:.2f} 秒")

        # 检查工作流是否完成了关键任务
        assert result.get("outline"), "Planner 未生成大纲"
        assert result.get("sub_questions"), "Planner 未生成子问题"
        assert evidence, "Researcher 未收集到证据"
        assert report.strip(), "Writer 未生成报告"

        print("\nMulti-Agent 工作流测试通过")

    except Exception as exc:
        print(f"\n测试失败：{type(exc).__name__}: {exc}")


if __name__ == "__main__":
    # 启动异步测试
    asyncio.run(main())