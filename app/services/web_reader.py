import httpx
import trafilatura


async def fetch_webpage(url: str) -> dict[str, str]:
    """获取网页正文，返回网页链接和正文内容。"""

    # 只允许 HTTP 或 HTTPS 链接
    if not url.startswith(("http://", "https://")):
        raise ValueError("网页地址必须以 http:// 或 https:// 开头")

    # 添加常见网页请求头，部分网站会检查这些信息
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/130.0.0.0 Safari/537.36"
        ),
        "Accept": (
            "text/html,application/xhtml+xml,application/xml;"
            "q=0.9,image/avif,image/webp,*/*;q=0.8"
        ),
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    }

    # 创建异步 HTTP 客户端，并允许跟随网页重定向
    async with httpx.AsyncClient(
        timeout=20.0,
        follow_redirects=True,
        headers=headers,
    ) as client:
        response = await client.get(url)

        # HTTP 请求失败时抛出异常，例如 403、405、404
        response.raise_for_status()

        # 获取最终访问的 URL 和网页 HTML
        final_url = str(response.url)
        html = response.text

    # 提取网页主要正文
    content = trafilatura.extract(
        html,
        url=final_url,
        include_comments=False,
    )

    if not content:
        raise ValueError("网页正文提取失败")

    return {
        "url": final_url,
        "content": content,
    }