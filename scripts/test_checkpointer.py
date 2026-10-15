import asyncio
import sys

from app.core.checkpointer import postgres_checkpointer


async def main():
    # 测试 PostgreSQL 连接并初始化数据表
    async with postgres_checkpointer():
        print("PostgreSQL 连接成功，Checkpointer 初始化完成！")


if __name__ == "__main__":
    # Windows 下切换到 Psycopg 支持的事件循环
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(
            asyncio.WindowsSelectorEventLoopPolicy()
        )

    asyncio.run(main())