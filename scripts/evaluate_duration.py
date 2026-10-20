from datetime import datetime


def calculate_duration_seconds(
    started_at: datetime,
    finished_at: datetime,
) -> float:
    """计算调研任务耗时，单位为秒。"""

    # 防止混用带时区和不带时区的时间
    start_aware = started_at.utcoffset() is not None
    finish_aware = finished_at.utcoffset() is not None

    if start_aware != finish_aware:
        raise ValueError("开始时间和结束时间的时区信息必须一致")

    duration = (finished_at - started_at).total_seconds()

    if duration < 0:
        raise ValueError("结束时间不能早于开始时间")

    return round(duration, 3)