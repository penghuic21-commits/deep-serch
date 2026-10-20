from datetime import datetime, timedelta, timezone

from evaluate_duration import calculate_duration_seconds


def test_normal_duration():
    """测试正常的耗时计算。"""
    start = datetime(2026, 1, 1, 12, 0, 0)
    end = start + timedelta(seconds=12.5)

    assert calculate_duration_seconds(start, end) == 12.5


def test_zero_duration():
    """测试开始时间和结束时间相同。"""
    start = datetime(2026, 1, 1, 12, 0, 0)

    assert calculate_duration_seconds(start, start) == 0.0


def test_negative_duration():
    """结束时间早于开始时间时，应抛出异常。"""
    start = datetime(2026, 1, 1, 12, 0, 10)
    end = datetime(2026, 1, 1, 12, 0, 0)

    try:
        calculate_duration_seconds(start, end)
    except ValueError:
        pass
    else:
        raise AssertionError("结束时间早于开始时间时应抛出 ValueError")


def test_timezone_mismatch():
    """不能混用带时区和不带时区的时间。"""
    start = datetime(2026, 1, 1, 12, 0, 0)
    end = datetime(2026, 1, 1, 12, 0, 10, tzinfo=timezone.utc)

    try:
        calculate_duration_seconds(start, end)
    except ValueError:
        pass
    else:
        raise AssertionError("时区信息不一致时应抛出 ValueError")


if __name__ == "__main__":
    test_normal_duration()
    test_zero_duration()
    test_negative_duration()
    test_timezone_mismatch()

    print("耗时计算测试全部通过")