import asyncio
import sys
from uuid import uuid4
from typing import TypedDict

from langgraph.graph import START, END, StateGraph
from app.core.checkpointer import postgres_checkpointer


class TestState(TypedDict):
    """测试用的工作流状态。"""
    value: str


def test_node(state: TestState) -> dict:
    """原样返回输入数据，不调用外部 API。"""
    return {"value": state["value"]}


async def main():
    async with postgres_checkpointer() as checkpointer:
        # 创建最简单的 LangGraph 工作流
        workflow = StateGraph(TestState)
        workflow.add_node("test", test_node)
        workflow.add_edge(START, "test")
        workflow.add_edge("test", END)

        # 为工作流启用 PostgreSQL 状态持久化
        graph = workflow.compile(checkpointer=checkpointer)

        # 使用唯一 ID，避免与其他测试任务混淆
        config = {
            "configurable": {
                "thread_id": f"checkpoint-test-{uuid4()}"
            }
        }

        # 执行工作流，将状态写入 PostgreSQL
        result = await graph.ainvoke(
            {"value": "checkpoint-test"},
            config=config,
        )

        # 根据 thread_id 从 Checkpointer 中读取状态
        snapshot = await graph.aget_state(config)

        assert result["value"] == "checkpoint-test"
        assert snapshot.values["value"] == "checkpoint-test"

        print("测试通过：LangGraph 状态已保存并成功读取！")


if __name__ == "__main__":
    # Windows 下使用 Psycopg 支持的事件循环
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(
            asyncio.WindowsSelectorEventLoopPolicy()
        )

    asyncio.run(main())