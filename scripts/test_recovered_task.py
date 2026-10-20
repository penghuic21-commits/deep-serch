import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import main


async def test_recovered_task():
    """测试没有检查点时，从头执行并保存报告。"""

    thread_id = "test-thread"
    topic = "测试主题"
    verification = {"passed": True, "issues": []}

    fake_graph = SimpleNamespace(
        aget_state=AsyncMock(
            return_value=SimpleNamespace(values={}, next=())
        ),
        ainvoke=AsyncMock(
            return_value={
                "report": "测试报告",
                "citation_verification": verification,
            }
        ),
    )

    main.app.state.research_graph = fake_graph
    main.app.state.research_tasks = {
        thread_id: {"topic": topic, "status": "pending"}
    }

    # 模拟数据库操作，避免连接 PostgreSQL
    with (
        patch("main.update_task_status", new_callable=AsyncMock) as mock_update,
        patch("main.complete_task", new_callable=AsyncMock) as mock_complete,
    ):
        await main.run_recovered_task(thread_id, topic)

        # 没有检查点，应从初始状态开始执行
        fake_graph.ainvoke.assert_awaited_once_with(
            {
                "topic": topic,
                "evidence": [],
                "revision_count": 0,
            },
            config={"configurable": {"thread_id": thread_id}},
        )

        mock_complete.assert_awaited_once_with(
            thread_id, "测试报告", verification
        )
        assert main.app.state.research_tasks[thread_id]["status"] == "completed"
        # 验证内存中的报告和引用校验结果
        assert main.app.state.research_tasks[thread_id]["report"] == "测试报告"
        assert main.app.state.research_tasks[thread_id]["citation_verification"] == verification

    print("无检查点恢复测试通过")


async def test_resume_from_checkpoint():
    """测试存在未完成的检查点时，从断点继续执行。"""

    thread_id = "test-resume-thread"
    topic = "测试恢复主题"
    verification = {"passed": False, "issues": []}

    fake_graph = SimpleNamespace(
        aget_state=AsyncMock(
            return_value=SimpleNamespace(
                values={"topic": topic},
                next=("researcher",),
            )
        ),
        ainvoke=AsyncMock(
            return_value={
                "report": "恢复后的测试报告",
                "citation_verification": verification,
            }
        ),
    )

    main.app.state.research_graph = fake_graph
    main.app.state.research_tasks = {
        thread_id: {"topic": topic, "status": "pending"}
    }

    with (
        patch("main.update_task_status", new_callable=AsyncMock),
        patch("main.complete_task", new_callable=AsyncMock) as mock_complete,
    ):
        await main.run_recovered_task(thread_id, topic)

        # 有未完成的检查点，应传入 None 继续执行
        fake_graph.ainvoke.assert_awaited_once_with(
            None,
            config={"configurable": {"thread_id": thread_id}},
        )

        mock_complete.assert_awaited_once_with(
            thread_id, "恢复后的测试报告", verification
        )
        assert main.app.state.research_tasks[thread_id]["status"] == "completed"
        # 验证断点恢复后的结果也已写入内存
        assert main.app.state.research_tasks[thread_id]["report"] == "恢复后的测试报告"
        assert main.app.state.research_tasks[thread_id]["citation_verification"] == verification

    print("检查点恢复测试通过")


async def test_run_research_task():
    """测试普通调研任务能否保存报告和引用校验结果。"""

    thread_id = "test-normal-thread"
    topic = "测试主题"
    verification = {"passed": True, "issues": []}

    fake_graph = SimpleNamespace(
        ainvoke=AsyncMock(
            return_value={
                "report": "测试报告",
                "citation_verification": verification,
            }
        )
    )

    main.app.state.research_graph = fake_graph
    main.app.state.research_tasks = {
        thread_id: {"topic": topic, "status": "pending"}
    }

    with (
        patch("main.update_task_status", new_callable=AsyncMock) as mock_update,
        patch("main.complete_task", new_callable=AsyncMock) as mock_complete,
    ):
        await main.run_research_task(thread_id, topic)

        fake_graph.ainvoke.assert_awaited_once()
        mock_complete.assert_awaited_once_with(
            thread_id,
            "测试报告",
            verification,
            token_usage={
                "input_tokens": 0,
                "output_tokens": 0,
                "total_tokens": 0,
                "by_model": {},
            },
        )
        mock_complete.assert_awaited_once_with(
            thread_id,
            "测试报告",
            verification,
            token_usage={
                "input_tokens": 0,
                "output_tokens": 0,
                "total_tokens": 0,
                "by_model": {},
            },
        )

        assert main.app.state.research_tasks[thread_id]["status"] == "completed"
        assert main.app.state.research_tasks[thread_id]["report"] == "测试报告"

    print("普通调研任务测试通过")


async def run_tests():
    await test_recovered_task()
    await test_resume_from_checkpoint()
    await test_run_research_task()
    print("全部测试通过")


if __name__ == "__main__":
    asyncio.run(run_tests())