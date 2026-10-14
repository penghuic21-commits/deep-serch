import asyncio

from app.agents.planner import planner_node


async def main():
    """测试 Planner 的主题拆解能力。"""

    # 模拟用户提交的调研主题
    state = {
        "topic": "RAG 技术的核心原理、优化方法及应用场景"
    }

    try:
        # 调用 Planner 节点，获取规划结果
        result = await planner_node(state)

        # 打印生成的报告大纲
        print("========== 调研大纲 ==========")
        for index, section in enumerate(result["outline"], start=1):
            print(f"{index}. {section}")

        # 打印拆分后的子问题
        print("\n========== 调研子问题 ==========")
        for index, question in enumerate(
            result["sub_questions"], start=1
        ):
            print(f"{index}. {question}")

        # 检查结果数量是否符合预期
        assert 3 <= len(result["outline"]) <= 6
        assert 3 <= len(result["sub_questions"]) <= 5

        print("\nPlanner 测试通过")

    except Exception as exc:
        print(f"测试失败：{type(exc).__name__}: {exc}")


if __name__ == "__main__":
    # 启动异步测试函数
    asyncio.run(main())