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
    """搜索网页，并尽量收集指定数量的有效正文。"""

    # 第一步：搜索网页
    results = await search_web(
        query=query,
        max_results=max_results,
    )

    # 第二步：尝试读取所有搜索结果
    # 某些网站可能返回 403，_read_source 会捕获异常并返回 None
    tasks = [_read_source(item) for item in results]
    pages = await asyncio.gather(*tasks)

    # 第三步：过滤读取失败的网页
    valid_pages = [
        page for page in pages
        if page is not None
    ]

    # 第四步：只保留需要的有效网页
    return valid_pages[:max_pages]