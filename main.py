import asyncio
import sys
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import HTTPException
from pydantic import BaseModel, Field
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

class ResearchRequest(BaseModel):
    """调研请求参数"""
    topic: str=Field(
        min_length=5,
        max_length=500,
        description="需要调研的主题"
    )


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

@app.post("/research")
async def create_research(request: ResearchRequest):
    """创建并执行调研任务"""
    # 为本次任务生成唯一 ID，用于 LangGraph 状态持久化
    thread_id=str(uuid4())

    # LangGraph 使用 thread_id 标识需要保存和恢复的任务状态
    config={
        "configurable":{
            "thread_id": thread_id,
        }
    }

    try:
        # 调用多 Agent 工作流
        result=await app.state.research_graph.ainvoke(
            {
                "topic": request.topic,
                "evidence": [],
                "revision_count": 0,
            },
            config=config
        )
    except Exception as exc:
        # 保留服务端异常信息，方便排查问题
        raise HTTPException(
            status_code=500,
            detail="调研任务执行失败，请检查服务端日志",
        ) from exc

    return {
        "thread_id": thread_id,
        "topic": request.topic,
        "report": result.get("report", ""),
    }

@app.post("/research/{thread_id}/resume")
async def resume_research(thread_id: str):
    """从已保存的状态恢复调研任务"""
    graph=app.state.research_graph
    
    # 使用原任务ID定位PostgreSQL中保存的状态
    config={
        "configurable":{
            "thread_id": thread_id,
        }
    }

    #读取任务最近一次保存的状态
    snapshot=await graph.aget_state(config=config)

    #不存在已保存的状态
    if not snapshot.values:
        raise HTTPException(
            status_code=404,
            detail="未找到该任务的保存状态"
        )

    #没有待执行节点，说明任务已经完成
    if not snapshot.next:
        raise HTTPException(
            status_code=409,
            detail="该任务已完成或没有待恢复的节点"
        )

    try:
        #使用None从已有检查点继续执行，而不是重新提交主题
        result=await graph.ainoke(None,config=config)

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="任务恢复失败，请检查服务端日志",
        ) from exc

    return{
        "thread_id": thread_id,
        "report": result.get("report", ""),
    }


