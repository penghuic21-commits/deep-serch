import os

from dotenv import load_dotenv
from psycopg import AsyncConnection
from psycopg.rows import dict_row
load_dotenv()


def get_postgres_uri()-> str:
    """获取PostgreSQL数据库连接URI"""
    uri=os.getenv("POSTGRES_URI")

    if not uri:
        raise RuntimeError("未配置POSTGRES_URI")

    return uri

async def create_task(thread_id: str, topic: str):
    """创建调研任务记录。"""
    async with await AsyncConnection.connect(
        get_postgres_uri()
    ) as conn:
        await conn.execute(
            """
            INSERT INTO research_tasks (thread_id, topic)
            VALUES (%s, %s)
            """,
            (thread_id, topic),
        )


async def get_task(thread_id: str):
    """根据任务 ID 查询任务。"""
    async with await AsyncConnection.connect(
        get_postgres_uri(),
        row_factory=dict_row,
    ) as conn:
        cursor = await conn.execute(
            """
            SELECT *
            FROM research_tasks
            WHERE thread_id = %s
            """,
            (thread_id,),
        )

        # 没有找到任务时返回 None
        return await cursor.fetchone()


async def update_task_status(
    thread_id: str,
    status: str,
    error: str | None = None,
):
    """更新任务状态和错误信息。"""
    async with await AsyncConnection.connect(
        get_postgres_uri()
    ) as conn:
        await conn.execute(
            """
            UPDATE research_tasks
            SET status = %s,
                error = %s,
                updated_at = NOW()
            WHERE thread_id = %s
            """,
            (status, error, thread_id),
        )


async def complete_task(thread_id: str, report: str):
    """保存报告，并将任务标记为完成。"""
    async with await AsyncConnection.connect(
        get_postgres_uri()
    ) as conn:
        await conn.execute(
            """
            UPDATE research_tasks
            SET status = 'completed',
                report = %s,
                error = NULL,
                updated_at = NOW()
            WHERE thread_id = %s
            """,
            (report, thread_id),
        )


