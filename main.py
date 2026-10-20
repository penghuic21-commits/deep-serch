import asyncio
import sys
from contextlib import asynccontextmanager
from uuid import uuid4
from app.core.task_store import (
    create_task,
    get_task,
    update_task_status,
    complete_task,
    get_unfinished_tasks,
    reset_running_tasks,
)
from fastapi import HTTPException
from pydantic import BaseModel, Field
from fastapi import FastAPI
from fastapi import BackgroundTasks
from app.agents.graph import build_research_graph
from app.core.checkpointer import postgres_checkpointer
from langchain_core.callbacks import UsageMetadataCallbackHandler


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
        # 初始化内存中的任务记录
        app.state.research_tasks = {}

        # 将上次服务退出时遗留的运行中任务重置为等待状态
        reset_count = await reset_running_tasks()
        print(f"已重置 {reset_count} 个遗留任务")

        # 从 PostgreSQL 读取未完成的任务
        unfinished_tasks = await get_unfinished_tasks()

        for task in unfinished_tasks:
            thread_id=task["thread_id"]

            #将数据库中的任务信息恢复到内存
            app.state.research_tasks[thread_id] = {
                "topic": task["topic"],
                "status": task["status"],
            }

        print(f"已加载 {len(unfinished_tasks)} 个未完成的调研任务")

        #保存后台任务引用，便于服务关闭时统一管理
        app.state.recovery_tasks=[]

        for task in unfinished_tasks:
            recovery_task=asyncio.create_task(
                run_recovered_task(task["thread_id"], task["topic"])
            )
            app.state.recovery_tasks.append(recovery_task)

        try:
            #保持服务运行
            yield
        finally:
            await cancel_recovery_tasks(app.state.recovery_tasks)
            print("后台恢复任务已清理")

class ResearchRequest(BaseModel):
    """调研请求参数"""
    topic: str=Field(
        min_length=5,
        max_length=500,
        description="需要调研的主题"
    )

async def run_research_task(thread_id: str, topic: str):
    """在后台执行调研任务，并统计和保存 Token 使用量。"""
    tasks = app.state.research_tasks

    # 创建 Token 统计回调
    usage_callback = UsageMetadataCallbackHandler()

    def collect_token_usage() -> dict:
        """汇总各模型的 Token 使用量。"""
        model_usage = usage_callback.usage_metadata

        return {
            "input_tokens": sum(
                usage.get("input_tokens", 0)
                for usage in model_usage.values()
            ),
            "output_tokens": sum(
                usage.get("output_tokens", 0)
                for usage in model_usage.values()
            ),
            "total_tokens": sum(
                usage.get("total_tokens", 0)
                for usage in model_usage.values()
            ),
            "by_model": model_usage,
        }

    # 更新内存和数据库中的任务状态
    tasks[thread_id]["status"] = "running"
    await update_task_status(thread_id, "running")

    try:
        # 使用原来的 thread_id 保存工作流执行状态
        config = {
            "configurable": {
                "thread_id": thread_id,
            },
            "callbacks": [usage_callback],
        }

        result = await app.state.research_graph.ainvoke(
            {
                "topic": topic,
                "evidence": [],
                "revision_count": 0,
            },
            config=config,
        )

        # 工作流结束后，汇总本次 Token 使用量
        token_usage = collect_token_usage()

        # 保存报告、引用校验结果和 Token 使用量
        report = result.get("report", "")
        await complete_task(
            thread_id,
            report,
            result.get("citation_verification"),
            token_usage=token_usage,
        )

        # 更新内存中的任务记录
        tasks[thread_id]["status"] = "completed"
        tasks[thread_id]["report"] = report

    except Exception as exc:
        import logging

        logging.exception("调研任务执行失败：%s", thread_id)

        error = f"任务执行失败，错误类型：{type(exc).__name__}"

        tasks[thread_id]["status"] = "failed"
        tasks[thread_id]["error"] = error

        # 将失败状态同步到 PostgreSQL
        await update_task_status(thread_id, "failed", error)

    finally:
        # 即使任务失败，也保留已经统计到的 Token 用量
        token_usage = collect_token_usage()
        tasks[thread_id]["token_usage"] = token_usage

        print(f"调研任务 {thread_id} 的 Token 用量：{token_usage}")

async def run_recovered_task(thread_id: str, topic: str):
    """服务重启后恢复未完成的调研任务"""
    config={
        "configurable": {
            "thread_id": thread_id,
        }
    }
    graph=app.state.research_graph

    try:
        await update_task_status(thread_id, "running")

        # 检查该任务是否存在可恢复的LangGraph检查点
        snapshot=await graph.aget_state(config)

        if snapshot.values and snapshot.next:
            # 存在未完成的执行状态，从检查点继续
            result=await graph.ainvoke(None,config=config)
        else:
            # 没有可恢复的执行状态，从头开始
            result=await graph.ainvoke(
                {
                    "topic": topic,
                    "evidence": [],
                    "revision_count": 0,
                },
                config=config
            )

        # 保存调研报告
        await complete_task(
            thread_id,
            result["report"],
            result.get("citation_verification"),
        )

        # 更新内存中的任务记录
        task = app.state.research_tasks[thread_id]
        task["status"] = "completed"
        task["report"] = result["report"]
        task["citation_verification"] = result.get("citation_verification")


    except asyncio.CancelledError:

        # 服务关闭导致任务取消，将状态恢复为等待执行

        try:

            await update_task_status(thread_id, "pending")

        except Exception as e:

            print(f"重置任务状态失败: {thread_id}，原因: {e}")

        finally:

            app.state.research_tasks[thread_id]["status"] = "pending"

        print(f"恢复任务已取消，等待下次执行: {thread_id}")

        raise


    except Exception as e:

        # 普通异常仍然标记为失败

        await update_task_status(thread_id, "failed", str(e))

        app.state.research_tasks[thread_id]["status"] = "failed"

        print(f"恢复调研任务 {thread_id} 失败: {e}")

async def cancel_recovery_tasks(tasks:list[asyncio.Task])->None:
    """取消未完成的恢复任务，并等待它们结束"""

    # 取消所有尚未结束任务
    for task in tasks:
        if not task.done():
            task.cancel()

    # 等待任务结束，避免遗留后台协程
    if tasks:
        await asyncio.gather(
            *tasks,
            return_exceptions=True
        )


async def run_resume_task(thread_id: str):
    """从 PostgreSQL 检查点恢复调研任务。"""
    import logging

    tasks = app.state.research_tasks

    try:
        # 更新任务状态
        tasks[thread_id]["status"] = "running"
        await update_task_status(thread_id, "running")

        config = {
            "configurable": {
                "thread_id": thread_id,
            }
        }

        # 使用原来的 thread_id，从已有检查点继续执行
        result = await app.state.research_graph.ainvoke(
            None,
            config=config,
        )

        # 保存调研报告和完成状态
        report = result.get("report", "")
        await complete_task(
            thread_id,
            result["report"],
            result.get("citation_verification"),
        )

        tasks[thread_id]["status"] = "completed"
        tasks[thread_id]["report"] = report

    except Exception as exc:
        logging.exception("恢复调研任务失败：%s", thread_id)

        error = (
            f"任务恢复失败，错误类型：{type(exc).__name__}"
        )

        tasks[thread_id]["status"] = "failed"
        tasks[thread_id]["error"] = error

        # 将失败状态持久化
        await update_task_status(
            thread_id,
            "failed",
            error,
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
async def create_research(
        request: ResearchRequest,
        background_tasks: BackgroundTasks,
):
    """提交调研任务并立即返回任务 ID。"""
    thread_id = str(uuid4())

    # 先将任务保存到 PostgreSQL
    await create_task(thread_id, request.topic)

    # 保留内存记录，供当前版本的后台任务管理使用
    app.state.research_tasks[thread_id] = {
        "topic": request.topic,
        "status": "pending",
    }

    # 先登记任务
    app.state.research_tasks[thread_id] = {
        "topic": request.topic,
        "status": "pending",
    }

    # 将调研任务交给后台执行
    background_tasks.add_task(
        run_research_task,
        thread_id,
        request.topic,
    )

    return {
        "thread_id": thread_id,
        "topic": request.topic,
        "status": "pending",
    }

@app.post("/research/{thread_id}/resume")
async def resume_research(
    thread_id: str,
    background_tasks: BackgroundTasks,
):
    """提交调研任务恢复请求。"""

    # 从 PostgreSQL 查询任务，不依赖内存记录
    task = await get_task(thread_id)

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="未找到该调研任务",
        )

    # 只允许恢复失败的任务
    if task["status"] != "failed":
        raise HTTPException(
            status_code=409,
            detail="只有失败的任务才能执行恢复",
        )

    config = {
        "configurable": {
            "thread_id": thread_id,
        }
    }

    # 检查 LangGraph 是否存在可恢复的工作流状态
    snapshot = await app.state.research_graph.aget_state(config)

    if not snapshot.values:
        raise HTTPException(
            status_code=404,
            detail="未找到任务的保存状态",
        )

    if not snapshot.next:
        raise HTTPException(
            status_code=409,
            detail="该任务没有待恢复的工作流节点",
        )

    # 将任务状态更新为等待恢复
    await update_task_status(thread_id, "pending")

    # 重建内存记录，兼容现有的后台任务函数
    app.state.research_tasks[thread_id] = {
        "topic": task["topic"],
        "status": "pending",
    }

    background_tasks.add_task(
        run_resume_task,
        thread_id,
    )

    return {
        "thread_id": thread_id,
        "status": "pending",
        "message": "任务恢复请求已提交",
    }

@app.get("/research/{thread_id}")
async def get_research_status(thread_id: str):
    """查询调研任务状态和结果"""
    # 从 PostgreSQL 查询任务，不再依赖内存记录
    task = await get_task(thread_id)

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="未找到该调研任务",
        )

    return task
