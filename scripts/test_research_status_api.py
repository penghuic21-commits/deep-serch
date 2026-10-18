import asyncio
import sys
from uuid import uuid4
from unittest.mock import AsyncMock, patch

# Windows 下使用 Psycopg 支持的事件循环
if sys.platform == "win32":
    asyncio.set_event_loop_policy(
        asyncio.WindowsSelectorEventLoopPolicy()
    )

from fastapi.testclient import TestClient
from psycopg import AsyncConnection

from main import app
from app.core.task_store import create_task, get_postgres_uri


async def delete_test_task(thread_id: str):
    """删除本次测试创建的任务记录。"""
    async with await AsyncConnection.connect(
        get_postgres_uri()
    ) as conn:
        await conn.execute(
            "DELETE FROM research_tasks WHERE thread_id = %s",
            (thread_id,),
        )


def main():
    thread_id = str(uuid4())
    topic = "测试数据库持久化"

    try:
        # 先直接写入数据库，不执行真实调研
        asyncio.run(create_task(thread_id, topic))

        # 启动应用并测试查询接口
        # 禁止测试期间自动恢复任务，避免影响测试状态
        with patch(
                "main.get_unfinished_tasks",
                new_callable=AsyncMock,
                return_value=[],
        ):
            with TestClient(app) as client:
                # 移除内存记录，确保接口依赖数据库
                app.state.research_tasks.pop(thread_id, None)

                response = client.get(f"/research/{thread_id}")

                assert response.status_code == 200, response.text
                assert "citation_verification" in response.json()

                data = response.json()
                assert data["thread_id"] == thread_id
                assert data["topic"] == topic
                assert data["status"] == "pending"
                assert "citation_verification" in data

                print("测试通过：任务状态接口成功读取 PostgreSQL 数据。")

    finally:
        # 清理测试记录，不影响其他任务
        asyncio.run(delete_test_task(thread_id))


if __name__ == "__main__":
    main()