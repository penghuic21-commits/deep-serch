import asyncio

from app.agents.researcher import researcher_node


async def main():
    """测试 Researcher 的调研能力。"""

    # 模拟一个 Researcher 接收到的任务
    state = {
        "research_question": "LangGraph 的 StateGraph 如何管理工作流状态？"
    }

    try:
        # 执行 Researcher 节点
        result = await researcher_node(state)

        # 获取收集到的证据列表
        evidence_list = result["evidence"]

        print(f"成功收集 {len(evidence_list)} 条证据")

        # 展示每条证据的来源和摘要
        for index, item in enumerate(evidence_list, start=1):
            print(f"\n第 {index} 条证据")
            print(f"标题：{item['title']}")
            print(f"链接：{item['url']}")
            print(f"摘要：{item['summary']}")

            # 展示原文证据校验结果
            print(f"证据校验：{item['verification']}")

        # 检查是否成功获取证据
        assert evidence_list, "没有收集到有效证据"

        print("\nResearcher 测试通过")

    except Exception as exc:
        print(f"测试失败：{type(exc).__name__}: {exc}")


if __name__ == "__main__":
    # 启动异步测试
    asyncio.run(main())