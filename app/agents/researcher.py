from pip._internal.index import sources

from app.agents.state import ResearchState
from app.services.research_service import collect_evidence
from app.services.summary_service import summarize_source


async def researcher_node(state:ResearchState)->dict:
    """针对一个子问题搜索资料并整理调研证据。"""

    # 获取当前需要研究的子问题
    question=state.get("research_question", "").strip()

    if not question:
        raise ValueError("调研子问题不能为空")

    # 第一步：搜索网页并收集正文
    sources=await collect_evidence(
        query=question,
        max_results=5,
        max_pages=3
    )

    # 没有可用网页时，返回空证据列表
    if not sources:
        return {"evidence": []}

    # 第二步：逐个网页生成结构化摘要
    evidence_list = []

    for source in sources:
        try:
            # 生成摘要，并校验引用文本是否存在于原文
            summary=await summarize_source(source)

            #整理结果，保留来源与证据
            evidence_list.append({
                "question": question,
                "title":summary["title"],
                "url": summary["url"],
                "summary": summary["summary"],
                "evidence_points": summary["evidence_points"],
                "verification": summary["verification"],
            })

        except Exception as exc:
            # 单个网页处理失败，不影响其他网页
            print(
                f"摘要处理失败：{source.get('url', '')}，"
                f"原因：{exc}"
            )

        # 第三步：返回本节点收集到的证据
        return {"evidence": evidence_list}