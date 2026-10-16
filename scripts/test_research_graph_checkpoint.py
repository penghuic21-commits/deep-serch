import asyncio
import sys

from app.core.checkpointer import postgres_checkpointer
from app.agents.graph import build_research_graph


async def main():
    # 建立 PostgreSQL 连接
    async with postgres_checkpointer() as checkpointer:
        # 构建实际调研工作流，并接入状态持久化
        graph = build_research_graph(checkpointer=checkpointer)

        # 检查工作流节点是否加载成功
        expected_nodes = {
            "planner",
            "researcher",
            "critic",
            "prepare_revision",
            "writer",
        }

        actual_nodes = set(graph.get_graph().nodes.keys())
        missing_nodes = expected_nodes - actual_nodes

        assert not missing_nodes, f"缺少工作流节点：{missing_nodes}"

        print("测试通过：实际调研工作流已接入 PostgreSQL Checkpointer！")
        print(f"工作流节点：{sorted(expected_nodes)}")


if __name__ == "__main__":
    # Windows 下使用 Psycopg 支持的事件循环
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(
            asyncio.WindowsSelectorEventLoopPolicy()
        )

    asyncio.run(main())