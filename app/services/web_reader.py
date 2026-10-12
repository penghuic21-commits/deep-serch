import httpx
import trafilatura


async def fetch_webpage(url: str) -> dict[str, str]:
    """获取网页正文，返回网页链接和正文内容。"""

    # 只允许 HTTP 或 HTTPS 链接
    if not url.startswith(("http://", "https://")):
        raise ValueError("网页地址必须以 http:// 或 https:// 开头")

    # 创建异步 HTTP 客户端，并允许跟随网页重定向
    async with httpx.AsyncClient(
        timeout=20.0,
        follow_redirects=True
    ) as client:
        response = await client.get(url)

        # HTTP 请求失败时抛出异常，例如 404、500
        response.raise_for_status()

        # 获取最终访问的 URL 和网页 HTML
        final_url = str(response.url)
        html = response.text

    # 提取网页主要正文，排除评论内容
    content = trafilatura.extract(
        html,
        url=final_url,
        include_comments=False
    )

    # 部分网页可能无法提取正文
    if not content:
        raise ValueError("网页正文提取失败")

    return {
        "url": final_url,
        "content": content
    }
