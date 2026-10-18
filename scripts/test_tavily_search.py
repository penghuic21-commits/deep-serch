import asyncio
import os
from unittest.mock import AsyncMock, patch

from app.services import tavily_search


class FakeResponse:
    """模拟 Tavily 的 HTTP 响应。"""

    def raise_for_status(self):
        pass

    def json(self):
        return {
            "results": [
                {
                    "title": "Python 官方网站",
                    "url": "https://www.python.org/",
                    "content": "Python 编程语言",
                }
            ]
        }


class FakeAsyncClient:
    """模拟异步 HTTP 客户端，不发送真实网络请求。"""

    def __init__(self, *args, **kwargs):
        self.post = AsyncMock(return_value=FakeResponse())

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False


async def test_search_cache():
    """验证重复搜索会命中缓存。"""

    # 清理缓存，保证测试独立
    tavily_search._search_cache.clear()

    try:
        fake_client = FakeAsyncClient()

        with patch.dict(os.environ, {"TAVILY_API_KEY": "test-key"}):
            with patch(
                "app.services.tavily_search.httpx.AsyncClient",
                return_value=fake_client,
            ) as mock_client:

                # 第一次搜索：模拟发送 HTTP 请求
                first = await tavily_search.search_web("Python", 3)

                # 第二次搜索：应该直接命中缓存
                second = await tavily_search.search_web("Python", 3)

                assert first == second

                # HTTP 客户端只创建一次
                mock_client.assert_called_once_with(timeout=30.0)

                # HTTP 请求只发送一次
                fake_client.post.assert_awaited_once()

        print("搜索缓存测试通过")

    finally:
        # 清理缓存，避免影响其他测试
        tavily_search._search_cache.clear()

async def test_expired_cache():
    """测试缓存过期后会重新请求 Tavily。"""

    tavily_search._search_cache.clear()

    # 手动放入一条已过期的缓存
    tavily_search._search_cache[("Python", 3)] = (
        0,
        [{"title": "旧结果", "url": "", "content": ""}],
    )

    fake_client = FakeAsyncClient()

    try:
        with patch.dict(os.environ, {"TAVILY_API_KEY": "test-key"}):
            with patch(
                "app.services.tavily_search.httpx.AsyncClient",
                return_value=fake_client,
            ):
                result = await tavily_search.search_web("Python", 3)

        # 过期缓存应被丢弃，返回新的模拟搜索结果
        assert result[0]["title"] == "Python 官方网站"

        # 确认重新发送了一次 HTTP 请求
        fake_client.post.assert_awaited_once()

        print("缓存过期测试通过")

    finally:
        tavily_search._search_cache.clear()

async def test_cache_max_size():
    """测试缓存达到上限后，会淘汰最早加入的记录。"""

    tavily_search._search_cache.clear()

    # 临时将缓存上限调小，方便测试
    old_limit = tavily_search._SEARCH_CACHE_MAX_SIZE
    tavily_search._SEARCH_CACHE_MAX_SIZE = 2

    now = tavily_search.time.monotonic()

    # 预先放入两条未过期的缓存
    tavily_search._search_cache[("旧查询1", 3)] = (
        now + 300,
        [{"title": "旧结果1", "url": "", "content": ""}],
    )
    tavily_search._search_cache[("旧查询2", 3)] = (
        now + 300,
        [{"title": "旧结果2", "url": "", "content": ""}],
    )

    fake_client = FakeAsyncClient()

    try:
        with patch.dict(os.environ, {"TAVILY_API_KEY": "test-key"}):
            with patch(
                "app.services.tavily_search.httpx.AsyncClient",
                return_value=fake_client,
            ):
                await tavily_search.search_web("新查询", 3)

        # 最早加入的记录应被淘汰
        assert ("旧查询1", 3) not in tavily_search._search_cache

        # 较新的记录和新查询结果应保留
        assert ("旧查询2", 3) in tavily_search._search_cache
        assert ("新查询", 3) in tavily_search._search_cache
        assert len(tavily_search._search_cache) == 2

        print("缓存容量测试通过")

    finally:
        # 恢复原配置，清理测试数据
        tavily_search._SEARCH_CACHE_MAX_SIZE = old_limit
        tavily_search._search_cache.clear()


if __name__ == "__main__":
    asyncio.run(test_search_cache())
    asyncio.run(test_expired_cache())
    asyncio.run(test_cache_max_size())