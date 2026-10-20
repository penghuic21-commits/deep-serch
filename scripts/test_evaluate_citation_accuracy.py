from evaluate_citation_accuracy import (
    calculate_citation_accuracy,
    evaluate_verification_result,
)


def test_normal_accuracy():
    """测试正常计算引用准确率。"""
    assert calculate_citation_accuracy(10, 8) == 0.8
    assert calculate_citation_accuracy(5, 5) == 1.0
    assert calculate_citation_accuracy(10, 0) == 0.0


def test_zero_claims():
    """没有可评估的论断时，准确率应为 None。"""
    assert calculate_citation_accuracy(0, 0) is None


def test_invalid_input():
    """测试非法数量应抛出 ValueError。"""
    invalid_cases = [
        (-1, 0),
        (5, -1),
        (5, 6),
    ]

    for total, supported in invalid_cases:
        try:
            calculate_citation_accuracy(total, supported)
        except ValueError:
            pass
        else:
            raise AssertionError(
                f"输入 ({total}, {supported}) 应触发 ValueError"
            )

def test_evaluate_verification_result():
    """测试将引用校验结果转换为评测指标。"""

    verification = {
        "passed": False,
        "total_claims": 10,
        "supported_claims": 8,
        "issues": [],
        "verification_error": None,
    }

    result = evaluate_verification_result(verification)

    assert result["total_claims"] == 10
    assert result["supported_claims"] == 8
    assert result["citation_accuracy"] == 0.8

    # 校验无法执行时，准确率应为 None
    failed_verification = {
        "total_claims": 0,
        "supported_claims": 0,
        "verification_error": "没有可用证据",
    }

    result = evaluate_verification_result(failed_verification)
    assert result["citation_accuracy"] is None

    print("引用校验结果转换测试通过")


if __name__ == "__main__":
    test_normal_accuracy()
    test_zero_claims()
    test_invalid_input()
    test_evaluate_verification_result()

    print("引用准确率计算测试全部通过")