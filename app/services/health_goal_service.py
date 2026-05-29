from datetime import datetime, timedelta, timezone
from typing import List, Optional, Tuple, Dict
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models import User, HealthGoal, HealthGoalAlert, DailyRecord
from app.schemas.schemas import (
    HealthGoalCreate,
    HealthGoalUpdate,
    MetricDeviation,
    GoalProgress,
    HealthGoalAlertOut,
    GoalCompletionStats,
    GoalCompletionStatsResponse,
    TrendPeriod,
)


METRIC_UNITS = {
    "weight": "kg",
    "systolic": "mmHg",
    "diastolic": "mmHg",
    "blood_sugar": "mmol/L",
}

METRIC_LABELS = {
    "weight": "体重",
    "systolic": "收缩压",
    "diastolic": "舒张压",
    "blood_sugar": "血糖",
}


def create_health_goal(db: Session, user: User, goal_in: HealthGoalCreate) -> HealthGoal:
    existing_active = db.query(HealthGoal).filter(
        HealthGoal.user_id == user.id,
        HealthGoal.is_active == True
    ).first()

    if existing_active:
        existing_active.is_active = False
        db.commit()

    goal = HealthGoal(
        user_id=user.id,
        weight_min=goal_in.weight_min,
        weight_max=goal_in.weight_max,
        systolic_min=goal_in.systolic_min,
        systolic_max=goal_in.systolic_max,
        diastolic_min=goal_in.diastolic_min,
        diastolic_max=goal_in.diastolic_max,
        blood_sugar_min=goal_in.blood_sugar_min,
        blood_sugar_max=goal_in.blood_sugar_max,
        alert_threshold_days=goal_in.alert_threshold_days,
        deadline=goal_in.deadline,
        start_date=goal_in.start_date,
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return goal


def update_health_goal(db: Session, user: User, goal_id: int, goal_in: HealthGoalUpdate) -> HealthGoal:
    goal = db.query(HealthGoal).filter(
        HealthGoal.id == goal_id,
        HealthGoal.user_id == user.id
    ).first()

    if not goal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="健康目标不存在"
        )

    update_data = goal_in.model_dump(exclude_unset=True)
    
    if update_data.get("is_active") is True:
        existing_active = db.query(HealthGoal).filter(
            HealthGoal.user_id == user.id,
            HealthGoal.is_active == True,
            HealthGoal.id != goal_id
        ).first()

        if existing_active:
            existing_active.is_active = False
            db.commit()

    for field, value in update_data.items():
        setattr(goal, field, value)

    db.commit()
    db.refresh(goal)
    return goal


def get_health_goal(db: Session, user: User, goal_id: int) -> HealthGoal:
    goal = db.query(HealthGoal).filter(
        HealthGoal.id == goal_id,
        HealthGoal.user_id == user.id
    ).first()

    if not goal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="健康目标不存在"
        )
    return goal


def get_active_health_goal(db: Session, user: User) -> Optional[HealthGoal]:
    return db.query(HealthGoal).filter(
        HealthGoal.user_id == user.id,
        HealthGoal.is_active == True
    ).first()


def get_all_health_goals(db: Session, user: User, skip: int = 0, limit: int = 100) -> List[HealthGoal]:
    return db.query(HealthGoal).filter(
        HealthGoal.user_id == user.id
    ).order_by(HealthGoal.created_at.desc()).offset(skip).limit(limit).all()


def delete_health_goal(db: Session, user: User, goal_id: int) -> None:
    goal = db.query(HealthGoal).filter(
        HealthGoal.id == goal_id,
        HealthGoal.user_id == user.id
    ).first()

    if not goal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="健康目标不存在"
        )

    db.delete(goal)
    db.commit()


def _calculate_deviation(
    current_value: Optional[float],
    min_val: Optional[float],
    max_val: Optional[float]
) -> Tuple[Optional[float], bool]:
    if current_value is None or (min_val is None and max_val is None):
        return None, True

    if min_val is not None and max_val is not None:
        if min_val <= current_value <= max_val:
            return 0.0, True
        if current_value < min_val:
            deviation = ((min_val - current_value) / min_val) * 100
        else:
            deviation = ((current_value - max_val) / max_val) * 100
        return round(deviation, 2), False

    if min_val is not None:
        if current_value >= min_val:
            return 0.0, True
        deviation = ((min_val - current_value) / min_val) * 100
        return round(deviation, 2), False

    if max_val is not None:
        if current_value <= max_val:
            return 0.0, True
        deviation = ((current_value - max_val) / max_val) * 100
        return round(deviation, 2), False

    return None, True


def _get_latest_record(db: Session, user: User) -> Optional[DailyRecord]:
    return db.query(DailyRecord).filter(
        DailyRecord.user_id == user.id
    ).order_by(DailyRecord.record_date.desc()).first()


def calculate_metric_deviations(db: Session, user: User, goal: HealthGoal) -> List[MetricDeviation]:
    latest_record = _get_latest_record(db, user)
    deviations = []

    metrics = [
        ("weight", goal.weight_min, goal.weight_max, latest_record.weight if latest_record else None),
        ("systolic", goal.systolic_min, goal.systolic_max, latest_record.systolic if latest_record else None),
        ("diastolic", goal.diastolic_min, goal.diastolic_max, latest_record.diastolic if latest_record else None),
        ("blood_sugar", goal.blood_sugar_min, goal.blood_sugar_max, latest_record.blood_sugar if latest_record else None),
    ]

    for metric, min_val, max_val, current_value in metrics:
        if min_val is None and max_val is None:
            continue

        deviation_percent, is_within_range = _calculate_deviation(
            float(current_value) if current_value is not None else None,
            float(min_val) if min_val is not None else None,
            float(max_val) if max_val is not None else None
        )

        deviations.append(MetricDeviation(
            metric=metric,
            current_value=float(current_value) if current_value is not None else None,
            target_min=float(min_val) if min_val is not None else None,
            target_max=float(max_val) if max_val is not None else None,
            deviation_percent=deviation_percent,
            is_within_range=is_within_range,
            unit=METRIC_UNITS[metric]
        ))

    return deviations


def _is_record_within_goal(record: DailyRecord, goal: HealthGoal) -> bool:
    metrics = [
        (record.weight, goal.weight_min, goal.weight_max),
        (record.systolic, goal.systolic_min, goal.systolic_max),
        (record.diastolic, goal.diastolic_min, goal.diastolic_max),
        (record.blood_sugar, goal.blood_sugar_min, goal.blood_sugar_max),
    ]

    for value, min_val, max_val in metrics:
        if min_val is None and max_val is None:
            continue
        if value is None:
            continue
        _, is_within = _calculate_deviation(
            float(value),
            float(min_val) if min_val is not None else None,
            float(max_val) if max_val is not None else None
        )
        if not is_within:
            return False
    return True


def _is_metric_within_goal(record: DailyRecord, goal: HealthGoal, metric: str) -> Optional[bool]:
    metric_map = {
        "weight": (record.weight, goal.weight_min, goal.weight_max),
        "systolic": (record.systolic, goal.systolic_min, goal.systolic_max),
        "diastolic": (record.diastolic, goal.diastolic_min, goal.diastolic_max),
        "blood_sugar": (record.blood_sugar, goal.blood_sugar_min, goal.blood_sugar_max),
    }

    if metric not in metric_map:
        return None

    value, min_val, max_val = metric_map[metric]
    if min_val is None and max_val is None:
        return None
    if value is None:
        return None

    _, is_within = _calculate_deviation(
        float(value),
        float(min_val) if min_val is not None else None,
        float(max_val) if max_val is not None else None
    )
    return is_within


def calculate_goal_progress(db: Session, user: User, goal: HealthGoal) -> GoalProgress:
    total_days = (goal.deadline.date() - goal.start_date.date()).days + 1

    records = db.query(DailyRecord).filter(
        DailyRecord.user_id == user.id,
        DailyRecord.record_date >= goal.start_date,
        DailyRecord.record_date <= goal.deadline
    ).order_by(DailyRecord.record_date).all()

    daily_achieved = {}
    for record in records:
        record_date = record.record_date.date()
        is_within = _is_record_within_goal(record, goal)
        if record_date not in daily_achieved:
            daily_achieved[record_date] = is_within
        else:
            daily_achieved[record_date] = daily_achieved[record_date] and is_within

    achieved_days = sum(1 for v in daily_achieved.values() if v)

    progress_percent = round((achieved_days / total_days) * 100, 2) if total_days > 0 else 0.0

    metric_deviations = calculate_metric_deviations(db, user, goal)

    active_alerts_orm = db.query(HealthGoalAlert).filter(
        HealthGoalAlert.goal_id == goal.id,
        HealthGoalAlert.is_resolved == False
    ).all()

    active_alerts = [
        HealthGoalAlertOut(
            id=alert.id,
            goal_id=alert.goal_id,
            metric=alert.metric,
            alert_type=alert.alert_type,
            consecutive_days=alert.consecutive_days,
            message=alert.message,
            is_resolved=alert.is_resolved,
            created_at=alert.created_at,
        )
        for alert in active_alerts_orm
    ]

    return GoalProgress(
        goal_id=goal.id,
        total_days=total_days,
        achieved_days=achieved_days,
        progress_percent=progress_percent,
        metric_deviations=metric_deviations,
        active_alerts=active_alerts
    )


def check_and_create_alerts(db: Session, user: User, goal: HealthGoal, new_record_date: Optional[datetime] = None) -> List[HealthGoalAlert]:
    threshold = goal.alert_threshold_days
    new_alerts = []

    metrics_with_goals = []
    if goal.weight_min is not None or goal.weight_max is not None:
        metrics_with_goals.append("weight")
    if goal.systolic_min is not None or goal.systolic_max is not None:
        metrics_with_goals.append("systolic")
    if goal.diastolic_min is not None or goal.diastolic_max is not None:
        metrics_with_goals.append("diastolic")
    if goal.blood_sugar_min is not None or goal.blood_sugar_max is not None:
        metrics_with_goals.append("blood_sugar")

    for metric in metrics_with_goals:
        existing_alert = db.query(HealthGoalAlert).filter(
            HealthGoalAlert.goal_id == goal.id,
            HealthGoalAlert.metric == metric,
            HealthGoalAlert.is_resolved == False
        ).first()

        end_date = new_record_date or datetime.now(timezone.utc)
        end_date = end_date.replace(hour=23, minute=59, second=59, microsecond=0)

        lookup_days = threshold * 2
        start_date = end_date - timedelta(days=lookup_days)
        start_date = start_date.replace(hour=0, minute=0, second=0, microsecond=0)

        records = db.query(DailyRecord).filter(
            DailyRecord.user_id == user.id,
            DailyRecord.record_date >= start_date,
            DailyRecord.record_date <= end_date
        ).order_by(DailyRecord.record_date.desc()).all()

        daily_out_of_range = {}
        for record in records:
            record_date = record.record_date.date()
            if record_date in daily_out_of_range:
                if daily_out_of_range[record_date]:
                    continue
            is_within = _is_metric_within_goal(record, goal, metric)
            if is_within is False:
                daily_out_of_range[record_date] = True
            elif is_within is True:
                daily_out_of_range[record_date] = False

        consecutive_out = 0
        check_date = end_date.date()

        for _ in range(lookup_days + 1):
            if check_date in daily_out_of_range:
                if daily_out_of_range[check_date]:
                    consecutive_out += 1
                else:
                    break
            else:
                break

            check_date = check_date - timedelta(days=1)

        if consecutive_out >= threshold:
            if not existing_alert:
                message = f"{METRIC_LABELS[metric]}已连续{consecutive_out}天超出目标范围，请及时关注！"
                alert = HealthGoalAlert(
                    goal_id=goal.id,
                    user_id=user.id,
                    metric=metric,
                    alert_type="deviation",
                    consecutive_days=consecutive_out,
                    message=message
                )
                db.add(alert)
                new_alerts.append(alert)
            else:
                existing_alert.consecutive_days = consecutive_out
                existing_alert.message = f"{METRIC_LABELS[metric]}已连续{consecutive_out}天超出目标范围，请及时关注！"
                db.commit()
        else:
            if existing_alert:
                existing_alert.is_resolved = True
                existing_alert.resolved_at = datetime.now(timezone.utc)
                db.commit()

    db.commit()
    return new_alerts


def _convert_alert_to_schema(alert: HealthGoalAlert) -> HealthGoalAlertOut:
    return HealthGoalAlertOut(
        id=alert.id,
        goal_id=alert.goal_id,
        metric=alert.metric,
        alert_type=alert.alert_type,
        consecutive_days=alert.consecutive_days,
        message=alert.message,
        is_resolved=alert.is_resolved,
        created_at=alert.created_at,
    )


def get_active_alerts(db: Session, user: User) -> List[HealthGoalAlertOut]:
    alerts = db.query(HealthGoalAlert).filter(
        HealthGoalAlert.user_id == user.id,
        HealthGoalAlert.is_resolved == False
    ).order_by(HealthGoalAlert.created_at.desc()).all()
    return [_convert_alert_to_schema(alert) for alert in alerts]


def get_all_alerts(db: Session, user: User, skip: int = 0, limit: int = 100) -> List[HealthGoalAlertOut]:
    alerts = db.query(HealthGoalAlert).filter(
        HealthGoalAlert.user_id == user.id
    ).order_by(HealthGoalAlert.created_at.desc()).offset(skip).limit(limit).all()
    return [_convert_alert_to_schema(alert) for alert in alerts]


def resolve_alert(db: Session, user: User, alert_id: int) -> HealthGoalAlertOut:
    alert = db.query(HealthGoalAlert).filter(
        HealthGoalAlert.id == alert_id,
        HealthGoalAlert.user_id == user.id
    ).first()

    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="告警不存在"
        )

    alert.is_resolved = True
    alert.resolved_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(alert)
    return _convert_alert_to_schema(alert)


def calculate_goal_completion_stats(
    db: Session,
    user: User,
    goal: HealthGoal,
    period: TrendPeriod
) -> GoalCompletionStatsResponse:
    now = datetime.now(timezone.utc)

    if period == TrendPeriod.WEEK:
        start_date = now - timedelta(days=7)
        total_days = 7
    else:
        start_date = now - timedelta(days=30)
        total_days = 30

    records = db.query(DailyRecord).filter(
        DailyRecord.user_id == user.id,
        DailyRecord.record_date >= start_date,
        DailyRecord.record_date <= now
    ).order_by(DailyRecord.record_date).all()

    metrics_with_goals = []
    if goal.weight_min is not None or goal.weight_max is not None:
        metrics_with_goals.append("weight")
    if goal.systolic_min is not None or goal.systolic_max is not None:
        metrics_with_goals.append("systolic")
    if goal.diastolic_min is not None or goal.diastolic_max is not None:
        metrics_with_goals.append("diastolic")
    if goal.blood_sugar_min is not None or goal.blood_sugar_max is not None:
        metrics_with_goals.append("blood_sugar")

    stats = []
    for metric in metrics_with_goals:
        daily_metric_status = {}

        for record in records:
            is_within = _is_metric_within_goal(record, goal, metric)
            if is_within is not None:
                record_date = record.record_date.date()
                if record_date not in daily_metric_status:
                    daily_metric_status[record_date] = is_within
                else:
                    daily_metric_status[record_date] = daily_metric_status[record_date] and is_within

        days_with_data = len(daily_metric_status)
        in_range_days = sum(1 for v in daily_metric_status.values() if v)

        compliance_rate = round((in_range_days / total_days) * 100, 2) if total_days > 0 else 0.0

        stats.append(GoalCompletionStats(
            period=period,
            metric=metric,
            total_days=total_days,
            in_range_days=in_range_days,
            compliance_rate=compliance_rate
        ))

    return GoalCompletionStatsResponse(
        period=period,
        stats=stats
    )


def get_record_alerts(db: Session, user: User, record: DailyRecord) -> Tuple[bool, List[str]]:
    goal = get_active_health_goal(db, user)
    if not goal:
        return False, []

    alert_messages = []
    has_alert = False

    metrics = [
        ("weight", record.weight, goal.weight_min, goal.weight_max),
        ("systolic", record.systolic, goal.systolic_min, goal.systolic_max),
        ("diastolic", record.diastolic, goal.diastolic_min, goal.diastolic_max),
        ("blood_sugar", record.blood_sugar, goal.blood_sugar_min, goal.blood_sugar_max),
    ]

    for metric, value, min_val, max_val in metrics:
        if min_val is None and max_val is None:
            continue
        if value is None:
            continue

        _, is_within = _calculate_deviation(
            float(value),
            float(min_val) if min_val is not None else None,
            float(max_val) if max_val is not None else None
        )

        if not is_within:
            has_alert = True
            label = METRIC_LABELS[metric]
            unit = METRIC_UNITS[metric]
            if min_val is not None and max_val is not None:
                alert_messages.append(f"{label}{value}{unit}超出目标范围({min_val}-{max_val}{unit})")
            elif min_val is not None:
                alert_messages.append(f"{label}{value}{unit}低于目标下限({min_val}{unit})")
            elif max_val is not None:
                alert_messages.append(f"{label}{value}{unit}高于目标上限({max_val}{unit})")

    return has_alert, alert_messages
