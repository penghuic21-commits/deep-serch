import asyncio

from app.agents.graph import build_research_graph

async def main():
    """测试 Planner + 并行 Researcher 工作流。"""

    # 创建可执行的 LangGraph 工作流
    graph = build_research_graph()

    # 提交调研主题，启动工作流
    try:
        result = await graph.ainvoke({
            "topic": "LangGraph 的核心机制及应用场景"
        })

        # 查看 Planner 生成的大纲
        print("\n========== 调研大纲 ==========")
        for index, section in enumerate(
            result.get("outline", []), start=1
        ):
            print(f"{index}. {section}")

        # 查看拆分出的子问题
        print("\n========== 子问题 ==========")
        for index, question in enumerate(
            result.get("sub_questions", []), start=1
        ):
            print(f"{index}. {question}")

        # 查看多个 Researcher 合并后的证据
        evidence = result.get("evidence", [])
        print(f"\n========== 收集到 {len(evidence)} 条证据 ==========")

        for index, item in enumerate(evidence, start=1):
            print(f"\n证据 {index}")
            print(f"调研问题：{item['question']}")
            print(f"标题：{item['title']}")
            print(f"来源：{item['url']}")

        print("\n工作流执行完成")

    except Exception as exc:
        print(f"工作流执行失败：{type(exc).__name__}: {exc}")

if __name__ == "__main__":
    # 启动异步测试
    asyncio.run(main())