import os
import httpx
from dotenv import load_dotenv

# 加载项目根目录的 .env 配置
load_dotenv()

TAVILY_API_URL = "https://api.tavily.com/search"

async def search_web(
        query:str,
        max_results:int=5,
)->list[dict[str, str]]:
    """调用 Tavily 搜索网页，返回标题、链接和摘要。"""

    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key:
        raise RuntimeError("未配置 TAVILY_API_KEY")

    if not query.strip():
        raise ValueError("搜索关键词不能为空")
    payload = {
        "query": query,
        "max_results": max_results,
        "search_depth":"basic"
    }

    # 发送异步 HTTP 请求
    async with httpx.AsyncClient(timeout=30.0) as client:
        response=await client.post(
            TAVILY_API_URL,
            headers={"Authorization": f"Bearer {api_key}"},
            json=payload
        )
        response.raise_for_status()
        data=response.json()

    # 统一结果格式，供后续 Agent 使用
    return [
        {
            "title": item.get("title", ""),
            "url": item.get("url", ""),
            "content": item.get("content", ""),
        }
        for item in data.get("results", [])
    ]