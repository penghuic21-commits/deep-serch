from evaluate_coverage import calculate_coverage


def test_full_coverage():
    """所有预期要点都命中时，覆盖度应为 100%。"""
    report = "Python 可以用于 Web 开发和数据分析。"
    expected_points = ["Web 开发", "数据分析"]

    result = calculate_coverage(report, expected_points)

    assert result["coverage"] == 1.0
    assert result["covered_count"] == 2
    assert result["missing_points"] == []


def test_partial_coverage():
    """只命中部分要点时，覆盖度应正确计算。"""
    report = "Python 可以用于 Web 开发。"
    expected_points = ["Web 开发", "数据分析"]

    result = calculate_coverage(report, expected_points)

    assert result["coverage"] == 0.5
    assert result["covered_count"] == 1
    assert result["missing_points"] == ["数据分析"]


def test_empty_expected_points():
    """预期要点为空时，应抛出异常。"""
    try:
        calculate_coverage("测试报告", [])
    except ValueError:
        pass
    else:
        raise AssertionError("预期要点为空时应该抛出 ValueError")


def test_synonym_matching():
    """测试报告使用同义表达时，仍能命中预期要点。"""
    report = "RAG 无法彻底消除幻觉。"
    expected_points = ["RAG 不能完全消除幻觉"]
    point_aliases = {
        "RAG 不能完全消除幻觉": [
            "RAG 不能完全消除幻觉",
            "RAG 无法彻底消除幻觉",
        ]
    }

    result = calculate_coverage(
        report,
        expected_points,
        point_aliases,
    )

    assert result["coverage"] == 1.0
    assert result["covered_count"] == 1
    assert result["missing_points"] == []

    print("同义表达匹配测试通过")

if __name__ == "__main__":
    test_full_coverage()
    test_partial_coverage()
    test_empty_expected_points()
    test_synonym_matching()
    print("覆盖度计算测试全部通过")