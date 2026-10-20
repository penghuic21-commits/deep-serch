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


async def complete_task(
    thread_id: str,
    report: str,
    citation_verification: dict | None = None,
    token_usage: dict | None = None,
):
    """保存调研报告、引用校验结果和 Token 使用量。"""
    from psycopg.types.json import Jsonb

    # 将 Python 字典转换为 PostgreSQL JSONB 格式
    verification = (
        Jsonb(citation_verification)
        if citation_verification is not None
        else None
    )

    usage = (
        Jsonb(token_usage)
        if token_usage is not None
        else None
    )

    async with await AsyncConnection.connect(get_postgres_uri()) as conn:
        await conn.execute(
            """
            UPDATE research_tasks
            SET status = 'completed',
                report = %s,
                citation_verification = %s,
                token_usage = COALESCE(%s, token_usage),
                error = NULL,
                updated_at = NOW()
            WHERE thread_id = %s
            """,
            (report, verification, usage, thread_id),
        )

async def get_unfinished_tasks()->list[dict]:
    """查询等待执行或执行中断的任务"""
    async with await AsyncConnection.connect(
        get_postgres_uri(),
        row_factory=dict_row,
    ) as conn:
        cursor = await conn.execute(
            """
            SELECT thread_id, topic, status
            FROM research_tasks
            WHERE status IN ('pending', 'running')
            ORDER BY created_at ASC
            """
        )

        # 返回任务列表，每条记录都是一个字典
        return await cursor.fetchall()

async def reset_running_tasks()->int:
    """将服务异常退出后遗留的运行中任务重置为等待状态"""
    async with await AsyncConnection.connect(
        get_postgres_uri()
    )as conn:
        cursor=await conn.execute(
            """
            UPDATE research_tasks
            SET status='pending', updated_at=NOW()
            WHERE status='running'"""
        )

        return cursor.rowcount


