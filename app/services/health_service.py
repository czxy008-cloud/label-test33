import csv
import io
from datetime import datetime
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from fastapi import UploadFile, HTTPException, status
from app.models import User, DailyRecord, Exercise
from app.schemas.schemas import DailyRecordCreate, ExerciseCreate, DailyRecordOutWithAlerts
from app.utils.anomaly import check_anomaly
from app.services.health_goal_service import (
    get_active_health_goal,
    check_and_create_alerts,
    get_record_alerts,
)


def create_daily_record(db: Session, user: User, record_in: DailyRecordCreate) -> DailyRecord:
    is_abnormal, notes = check_anomaly(
        weight=record_in.weight,
        systolic=record_in.systolic,
        diastolic=record_in.diastolic,
        blood_sugar=record_in.blood_sugar,
    )
    record = DailyRecord(
        user_id=user.id,
        record_date=record_in.record_date,
        weight=record_in.weight,
        systolic=record_in.systolic,
        diastolic=record_in.diastolic,
        blood_sugar=record_in.blood_sugar,
        is_abnormal=is_abnormal,
        abnormal_notes=notes,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    goal = get_active_health_goal(db, user)
    if goal:
        check_and_create_alerts(db, user, goal, record_in.record_date)

    return record


def batch_import_csv(db: Session, user: User, file: UploadFile) -> dict:
    if not file.filename or not file.filename.endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="仅支持CSV文件格式",
        )

    content = file.file.read().decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(content))

    success_count = 0
    fail_count = 0
    errors = []

    for row_num, row in enumerate(reader, start=2):
        try:
            record_date_str = row.get("record_date", "").strip()
            if not record_date_str:
                fail_count += 1
                errors.append(f"第{row_num}行：缺少日期字段")
                continue

            try:
                record_date = datetime.fromisoformat(record_date_str)
            except ValueError:
                fail_count += 1
                errors.append(f"第{row_num}行：日期格式错误")
                continue

            weight = _parse_float(row.get("weight"))
            systolic = _parse_int(row.get("systolic"))
            diastolic = _parse_int(row.get("diastolic"))
            blood_sugar = _parse_float(row.get("blood_sugar"))

            is_abnormal, notes = check_anomaly(
                weight=weight, systolic=systolic, diastolic=diastolic, blood_sugar=blood_sugar
            )

            record = DailyRecord(
                user_id=user.id,
                record_date=record_date,
                weight=weight,
                systolic=systolic,
                diastolic=diastolic,
                blood_sugar=blood_sugar,
                is_abnormal=is_abnormal,
                abnormal_notes=notes,
            )
            db.add(record)
            success_count += 1
        except Exception as e:
            fail_count += 1
            errors.append(f"第{row_num}行：{str(e)}")

    db.commit()

    goal = get_active_health_goal(db, user)
    if goal and success_count > 0:
        check_and_create_alerts(db, user, goal)

    return {
        "success_count": success_count,
        "fail_count": fail_count,
        "errors": errors,
    }


def _parse_float(value: Optional[str]) -> Optional[float]:
    if value is None or value.strip() == "":
        return None
    try:
        return float(value.strip())
    except (ValueError, TypeError):
        return None


def _parse_int(value: Optional[str]) -> Optional[int]:
    if value is None or value.strip() == "":
        return None
    try:
        return int(float(value.strip()))
    except (ValueError, TypeError):
        return None


def get_daily_records(
    db: Session,
    user: User,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    abnormal_only: bool = False,
    skip: int = 0,
    limit: int = 100,
) -> List[DailyRecord]:
    query = db.query(DailyRecord).filter(DailyRecord.user_id == user.id)
    if start_date:
        query = query.filter(DailyRecord.record_date >= start_date)
    if end_date:
        query = query.filter(DailyRecord.record_date <= end_date)
    if abnormal_only:
        query = query.filter(DailyRecord.is_abnormal == True)
    query = query.order_by(DailyRecord.record_date.desc()).offset(skip)
    if limit > 0:
        query = query.limit(limit)
    return query.all()


def get_daily_records_with_alerts(
    db: Session,
    user: User,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    abnormal_only: bool = False,
    alert_only: bool = False,
    skip: int = 0,
    limit: int = 100,
) -> List[DailyRecordOutWithAlerts]:
    all_records = get_daily_records(db, user, start_date, end_date, abnormal_only, skip=0, limit=0)

    result = []
    for record in all_records:
        has_alert, alert_messages = get_record_alerts(db, user, record)
        record_out = DailyRecordOutWithAlerts(
            id=record.id,
            user_id=record.user_id,
            record_date=record.record_date,
            weight=record.weight,
            systolic=record.systolic,
            diastolic=record.diastolic,
            blood_sugar=record.blood_sugar,
            is_abnormal=record.is_abnormal,
            abnormal_notes=record.abnormal_notes,
            has_alert=has_alert,
            alert_messages=alert_messages,
        )
        result.append(record_out)

    if alert_only:
        result = [r for r in result if r.has_alert]

    return result[skip : skip + limit]


def create_exercise(db: Session, user: User, exercise_in: ExerciseCreate) -> Exercise:
    exercise = Exercise(
        user_id=user.id,
        exercise_type=exercise_in.exercise_type,
        duration_minutes=exercise_in.duration_minutes,
        calories_burned=exercise_in.calories_burned,
        exercise_date=exercise_in.exercise_date,
        notes=exercise_in.notes,
    )
    db.add(exercise)
    db.commit()
    db.refresh(exercise)
    return exercise


def get_exercises(
    db: Session,
    user: User,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    skip: int = 0,
    limit: int = 100,
) -> List[Exercise]:
    query = db.query(Exercise).filter(Exercise.user_id == user.id)
    if start_date:
        query = query.filter(Exercise.exercise_date >= start_date)
    if end_date:
        query = query.filter(Exercise.exercise_date <= end_date)
    query = query.order_by(Exercise.exercise_date.desc()).offset(skip).limit(limit)
    return query.all()