from fastapi import FastAPI

# 创建 FastAPI 应用实例
app = FastAPI(
    title="Deep Research API",
    description="多 Agent 深度调研系统",
    version="0.1.0",
)


@app.get("/health")
def health_check():
    """健康检查接口，用于验证服务是否正常运行。"""
    return {
        "status": "ok",
        "message": "Deep Research API is running",
    }