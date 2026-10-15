import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

# 加载项目根目录下的 .env 文件
load_dotenv()

@asynccontextmanager
async def postgres_checkpointer():
    """创建 PostgreSQL Checkpointer，并管理连接生命周期。"""
    postgres_uri=os.getenv("POSTGRES_URI")

    if not postgres_uri:
        raise RuntimeError("未配置 PostgreSQL URI，请检查.env文件。")

    async with AsyncPostgresSaver.from_conn_string(postgres_uri) as checkpointer:
        # 首次运行时，创建 Checkpointer 所需的数据表
        await checkpointer.setup()

        yield checkpointer