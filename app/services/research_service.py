import asyncio

from app.services.tavily_search import search_web
from app.services.web_reader import fetch_webpage

async def _read_source(item:dict)->dict | None:
    """读取单个网页，失败时跳过该网页。"""
    url = item.get("url", "")

    try:
        # 获取网页正文
        page = await fetch_webpage(url)

        return {
            "title": item.get("title", ""),
            "url": page["url"],
            "content": page["content"],
        }

    except Exception as exc:
        # 单个网页读取失败，不影响其他网页
        print(f"网页读取失败：{url}，原因：{exc}")
        return None

async def collect_evidence(
    query: str,
    max_results: int = 5,
    max_pages: int = 3,
) -> list[dict]:
    """搜索网页并收集正文证据。"""

    # 第一步：搜索相关网页
    results = await search_web(
        query=query,
        max_results=max_results,
    )

    # 第二步：并发读取前 max_pages 个网页
    tasks = [
        _read_source(item)
        for item in results[:max_pages]
    ]
    pages = await asyncio.gather(*tasks)

    # 第三步：过滤读取失败的网页
    return [page for page in pages if page is not None]