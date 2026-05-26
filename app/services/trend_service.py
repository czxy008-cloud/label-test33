from datetime import datetime, timedelta, timezone
from typing import List, Dict, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_
from app.models import User, DailyRecord
from app.schemas.schemas import TrendData, TrendPoint, TrendSummary, TrendPeriod
from app.utils.anomaly import check_anomaly


def _is_metric_abnormal(metric: str, record: DailyRecord) -> bool:
    is_abnormal, _ = check_anomaly(
        weight=record.weight if metric == "weight" else None,
        systolic=record.systolic if metric == "systolic" else None,
        diastolic=record.diastolic if metric == "diastolic" else None,
        blood_sugar=record.blood_sugar if metric == "blood_sugar" else None,
    )
    return is_abnormal


def get_trend_data(
    db: Session,
    user: User,
    metric: str,
    period: TrendPeriod,
) -> TrendData:
    valid_metrics = ["weight", "systolic", "diastolic", "blood_sugar"]
    if metric not in valid_metrics:
        raise ValueError(f"不支持的指标: {metric}，可选值: {', '.join(valid_metrics)}")

    now = datetime.now(timezone.utc)
    if period == TrendPeriod.WEEK:
        start_date = now - timedelta(days=7)
    else:
        start_date = now - timedelta(days=30)

    records = (
        db.query(DailyRecord)
        .filter(
            and_(
                DailyRecord.user_id == user.id,
                DailyRecord.record_date >= start_date,
                DailyRecord.record_date <= now,
            )
        )
        .order_by(DailyRecord.record_date.asc())
        .all()
    )

    data = []
    for record in records:
        value = getattr(record, metric, None)
        if value is not None:
            data.append(
                TrendPoint(
                    date=record.record_date.strftime("%Y-%m-%d"),
                    value=float(value),
                    is_abnormal=_is_metric_abnormal(metric, record),
                )
            )

    return TrendData(metric=metric, period=period, data=data)


def get_trend_summary(
    db: Session,
    user: User,
    metric: str,
    period: TrendPeriod,
) -> TrendSummary:
    valid_metrics = ["weight", "systolic", "diastolic", "blood_sugar"]
    if metric not in valid_metrics:
        raise ValueError(f"不支持的指标: {metric}，可选值: {', '.join(valid_metrics)}")

    now = datetime.now(timezone.utc)
    if period == TrendPeriod.WEEK:
        start_date = now - timedelta(days=7)
    else:
        start_date = now - timedelta(days=30)

    records = (
        db.query(DailyRecord)
        .filter(
            and_(
                DailyRecord.user_id == user.id,
                DailyRecord.record_date >= start_date,
                DailyRecord.record_date <= now,
            )
        )
        .order_by(DailyRecord.record_date.asc())
        .all()
    )

    values = []
    data = []
    abnormal_count = 0

    for record in records:
        value = getattr(record, metric, None)
        metric_abnormal = _is_metric_abnormal(metric, record)
        if value is not None:
            values.append(float(value))
            data.append(
                TrendPoint(
                    date=record.record_date.strftime("%Y-%m-%d"),
                    value=float(value),
                    is_abnormal=metric_abnormal,
                )
            )
            if metric_abnormal:
                abnormal_count += 1

    avg_val = sum(values) / len(values) if values else None
    min_val = min(values) if values else None
    max_val = max(values) if values else None
    latest_val = values[-1] if values else None

    return TrendSummary(
        metric=metric,
        period=period,
        avg=avg_val,
        min=min_val,
        max=max_val,
        latest=latest_val,
        abnormal_count=abnormal_count,
        data=data,
    )


def get_all_trends_summary(
    db: Session,
    user: User,
    period: TrendPeriod,
) -> Dict[str, TrendSummary]:
    metrics = ["weight", "systolic", "diastolic", "blood_sugar"]
    results = {}
    for metric in metrics:
        results[metric] = get_trend_summary(db, user, metric, period)
    return results