import asyncio
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.agents.graph import build_research_graph
from app.core.checkpointer import postgres_checkpointer


# Windows 下使用 Psycopg 支持的事件循环
if sys.platform == "win32":
    asyncio.set_event_loop_policy(
        asyncio.WindowsSelectorEventLoopPolicy()
    )

@asynccontextmanager
async def lifespan(app: FastAPI):
    """管理应用启动和关闭时的数据库连接。"""
    async with postgres_checkpointer() as checkpointer:
        # 构建带PostgreSQL状态持久化功能的工作流
        app.state.research_graph=build_research_graph(
            checkpointer=checkpointer
        )
        print("Deep Research工作流初始化成功")

        yield


# 创建 FastAPI 应用实例
app = FastAPI(
    title="Deep Research API",
    description="多 Agent 深度调研系统",
    version="0.1.0",
    lifespan=lifespan
)


@app.get("/health")
def health_check():
    """健康检查接口，用于验证服务是否正常运行。"""
    return {
        "status": "ok",
        "message": "Deep Research API is running",
    }




