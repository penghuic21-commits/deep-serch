import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import main


async def test_recovery_task_cleanup():
    """测试取消恢复任务后，状态是否恢复为 pending。"""

    thread_id = "test-cancel-thread"
    topic = "测试主题"
    started = asyncio.Event()

    async def wait_for_checkpoint(config):
        # 模拟任务运行期间等待检查点
        started.set()
        await asyncio.Event().wait()

    # 模拟 LangGraph，不调用真实模型
    fake_graph = SimpleNamespace(
        aget_state=AsyncMock(side_effect=wait_for_checkpoint),
        ainvoke=AsyncMock(),
    )

    # 模拟数据库操作
    main.update_task_status = AsyncMock()
    main.complete_task = AsyncMock()

    main.app.state.research_graph = fake_graph
    main.app.state.research_tasks = {
        thread_id: {
            "topic": topic,
            "status": "pending",
        }
    }

    # 启动任务，等待其进入检查点查询
    task = asyncio.create_task(
        main.run_recovered_task(thread_id, topic)
    )
    await started.wait()

    # 取消任务并等待清理完成
    await main.cancel_recovery_tasks([task])

    # 验证任务确实被取消
    assert task.cancelled()

    # 验证数据库状态被重置
    main.update_task_status.assert_any_await(
        thread_id,
        "pending",
    )

    # 验证内存状态被重置
    assert (
        main.app.state.research_tasks[thread_id]["status"]
        == "pending"
    )

    print("任务取消与状态重置测试通过")


if __name__ == "__main__":
    asyncio.run(test_recovery_task_cleanup())