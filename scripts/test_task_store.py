import asyncio
import sys
from uuid import uuid4

from psycopg import AsyncConnection

from app.core.task_store import (
    get_postgres_uri,
    create_task,
    get_task,
    update_task_status,
    complete_task,
)


async def main():
    # 使用随机 ID，避免与已有任务冲突
    thread_id = str(uuid4())
    topic = "测试调研主题"

    try:
        # 1. 测试创建任务
        await create_task(thread_id, topic)

        # 2. 测试查询任务6
        task = await get_task(thread_id)
        assert task is not None
        assert task["topic"] == topic
        assert task["status"] == "pending"
        print("创建和查询任务：通过")

        # 3. 测试更新任务状态及错误信息
        await update_task_status(
            thread_id,
            "failed",
            "测试错误",
        )

        task = await get_task(thread_id)
        assert task["status"] == "failed"
        assert task["error"] == "测试错误"
        print("更新任务状态：通过")

        # 4. 测试保存报告
        report = "这是一份测试报告"
        # 模拟引用校验结果
        verification = {
            "passed": False,
            "issues": [
                {
                    "claim": "测试论断",
                    "source_url": "https://example.com",
                    "reason": "来源内容不支持该论断",
                }
            ],
        }
        # 模拟 Token 使用量
        token_usage = {
            "input_tokens": 1000,
            "output_tokens": 500,
            "total_tokens": 1500,
            "by_model": {
                "deepseek-flash": {
                    "input_tokens": 1000,
                    "output_tokens": 500,
                    "total_tokens": 1500,
                }
            },
        }

        # 保存报告、引用校验结果和 Token 使用量
        await complete_task(
            thread_id,
            report,
            verification,
            token_usage=token_usage,
        )

        # 从数据库重新读取任务
        task = await get_task(thread_id)

        # 验证引用校验结果已正确保存
        assert task["citation_verification"] == verification

        task = await get_task(thread_id)
        assert task["status"] == "completed"
        assert task["report"] == report
        assert task["error"] is None
        print("保存报告：通过")
        # 验证 Token 使用量已正确保存到数据库
        assert task["token_usage"] == token_usage
        print("保存 Token 使用量：通过")

    finally:
        # 清理本次测试产生的数据，避免污染业务表
        async with await AsyncConnection.connect(
            get_postgres_uri()
        ) as conn:
            await conn.execute(
                "DELETE FROM research_tasks WHERE thread_id = %s",
                (thread_id,),
            )


if __name__ == "__main__":
    # Windows 下使用 Psycopg 支持的事件循环
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(
            asyncio.WindowsSelectorEventLoopPolicy()
        )

    asyncio.run(main())