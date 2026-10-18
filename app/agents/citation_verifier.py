import json

from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

from app.services.llm import get_chat_model


class CitationIssue(BaseModel):
    """存在问题的引用"""

    claim: str=Field(description="报告中的论断")
    source_url: str=Field(description="被引用的来源链接")
    reason: str=Field(description="引用存在的问题")

class CitationVerificationResult(BaseModel):
    """引用验证结果"""

    passed: bool=Field(description="所有检查是否通过")
    issues: list[CitationIssue]=Field(
        default_factory=list,
        description="未通过校验的引用列表"
    )

async def verify_citations(
        report:str,
        evidence:list[dict],
)->CitationVerificationResult:
    """检查报告中的引用是否得到证据支持"""

    # 没有证据时，不调用大模型，直接返回校验失败
    if not evidence:
        return CitationVerificationResult(
            passed=False,
            issues=[
                CitationIssue(
                    claim="整份报告",
                    source_url="",
                    reason="没有可用于验证报告引用的证据",
                )
            ],
        )

    # 只传递校验需要的证据字段，控制输入长度
    sources=[
        {
            "title": item.get("title", ""),
            "url": item.get("url", ""),
            "summary": (
                    item.get("summary")
                    or item.get("content")
                    or ""
            )[:2000],
        }
        for item in evidence
    ]

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            """
            你是一个严谨的调研报告引用校验员。

            请逐一检查报告中的引用：
            1. 判断来源内容是否支持对应论断。
            2. 不得仅凭来源标题判断论断正确。
            3. 证据不足、引用错配或来源无法支持论断时，
               将问题记录到 issues。
            4. 只有所有检查均通过时，passed 才能为 true。
            5. 不要把无法确认的内容判断为已验证。
            """
        ),
        (
            "human",
            "请检查以下报告和证据。\n\n"
            "报告：\n{report}\n\n"
            "证据：\n{evidence}"
        ),
    ])

    #使用结构化输出，让模型返回符合Pydantic模型的数据
    chain=prompt | get_chat_model().with_structured_output(CitationVerificationResult)

    return await chain.ainvoke({
        "report": report,
        "evidence":json.dumps(sources,ensure_ascii=False)
    })