import os
import httpx
from dotenv import load_dotenv
import time

# 加载项目根目录的 .env 配置
load_dotenv()

TAVILY_API_URL = "https://api.tavily.com/search"

# 搜索缓存：有效期 5 分钟，最多保存 100 条
_SEARCH_CACHE_TTL = 300
_SEARCH_CACHE_MAX_SIZE = 100

# 缓存格式：键 -> (过期时间, 搜索结果)
_search_cache: dict[
    tuple[str, int],
    tuple[float, list[dict[str, str]]]
] = {}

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

    # 使用关键词和结果数量作为缓存键
    cache_key=(query.strip(), max_results)
    cached=_search_cache.get(cache_key)

    if cached:
        expires_at,cached_results=cached

        #缓存未过期，直接返回，不请求Tavily
        if time.monotonic()<expires_at:
            return [item.copy() for item in cached_results]

        #缓存已过期，删除旧纪录
        _search_cache.pop(cache_key,None)

    payload = {
        "query": query.strip(),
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

    # 统一搜索结果格式
    results = [
        {
            "title": item.get("title", ""),
            "url": item.get("url", ""),
            "content": item.get("content", ""),
        }
        for item in data.get("results", [])
    ]

    # 缓存达到上限时，删除最早加入的记录
    if len(_search_cache) >= _SEARCH_CACHE_MAX_SIZE:
        _search_cache.pop(next(iter(_search_cache)))

    # 保存搜索结果和过期时间
    _search_cache[cache_key] = (
        time.monotonic() + _SEARCH_CACHE_TTL,
        [item.copy() for item in results],
    )

    return results