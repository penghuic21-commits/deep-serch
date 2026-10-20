import asyncio
from unittest.mock import patch
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda

from app.agents.citation_verifier import (
    CitationVerificationResult,
    verify_citations,
)


class FakeChatModel:
    """模拟大模型，避免真实 API 调用。"""

    def with_structured_output(self, schema):
        # 返回一个固定的校验结果
        return RunnableLambda(
            lambda _: schema(
                passed=True,
                total_claims=1,
                supported_claims=1,
                issues=[],
            )
        )

    async def ainvoke(self, prompt_value):
        """模拟普通聊天模型，返回 JSON 格式的消息。"""
        return AIMessage(
            content=(
                '{"passed": true, '
                '"total_claims": 1, '
                '"supported_claims": 1, '
                '"issues": []}'
            )
        )


async def test_citation_verifier():
    """测试引用校验模块能否返回结构化结果。"""

    report = "Python 是一种广泛使用的编程语言。[1]"

    evidence = [
        {
            "title": "Python 官方文档",
            "url": "https://www.python.org/",
            "summary": "Python 是一种编程语言。",
        }
    ]

    # 替换真实模型，测试期间不会请求 API
    with patch(
        "app.agents.citation_verifier.get_chat_model",
        return_value=FakeChatModel(),
    ):
        result = await verify_citations(report, evidence)

    # 验证返回类型和内容
    assert isinstance(result, CitationVerificationResult)
    assert result.passed is True
    assert result.issues == []
    assert result.total_claims == 1
    assert result.supported_claims == 1

    print("引用校验模块测试通过")

async def test_empty_evidence():
    """测试证据为空时，不调用大模型。"""

    # 模拟模型工厂，确认不会调用它
    with patch(
        "app.agents.citation_verifier.get_chat_model"
    ) as mock_model:
        result = await verify_citations(
            report="这是一份测试报告",
            evidence=[],
        )

    assert result.passed is False
    mock_model.assert_not_called()

    print("空证据测试通过")


if __name__ == "__main__":
    asyncio.run(test_citation_verifier())
    asyncio.run(test_empty_evidence())