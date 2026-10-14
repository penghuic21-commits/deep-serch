from app.agents.state import merge_evidence


def main():
    """测试证据合并逻辑，不调用任何外部 API。"""

    # 模拟首次调研得到的证据
    first = {
        "question": "LangGraph 如何管理状态？",
        "url": "https://example.com",
        "evidence_points": [
            {
                "claim": "状态由 State 管理",
                "evidence": "原文证据 A",
                "quote_found": True,
            }
        ],
    }

    # 模拟补充调研再次获取同一来源
    second = {
        "question": "LangGraph 如何管理状态？",
        "url": "https://example.com/",
        "evidence_points": [
            {
                "claim": "状态由 State 管理",
                "evidence": "原文证据 A",
                "quote_found": True,
            },
            {
                "claim": "节点可以更新状态",
                "evidence": "原文证据 B",
                "quote_found": False,
            },
        ],
    }

    # 合并两次调研结果
    result = merge_evidence([], [first, second])

    # 检查来源去重及证据合并是否正确
    assert len(result) == 1
    assert len(result[0]["evidence_points"]) == 2
    assert result[0]["verification"] == {
        "total": 2,
        "found": 1,
        "missing": 1,
    }

    print("测试通过：来源已去重，证据已合并。")


if __name__ == "__main__":
    main()