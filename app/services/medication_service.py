from datetime import datetime, timedelta, date
from typing import List, Optional, Tuple
from sqlalchemy import and_, or_, func
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models import User, Medication, MedicationCheckIn, DailyRecord
from app.schemas.schemas import (
    MedicationCreate,
    MedicationUpdate,
    MedicationCheckInCreate,
    FrequencyType,
)


def create_medication(db: Session, user: User, medication_in: MedicationCreate) -> Medication:
    if not medication_in.is_long_term and medication_in.end_date is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="非长期用药必须设置结束日期",
        )
    if medication_in.is_long_term and medication_in.end_date is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="长期用药无需设置结束日期",
        )
    if medication_in.end_date and medication_in.end_date <= medication_in.start_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="结束日期必须晚于开始日期",
        )
    
    medication = Medication(
        user_id=user.id,
        name=medication_in.name,
        dosage=medication_in.dosage,
        frequency_type=medication_in.frequency_type,
        frequency_value=medication_in.frequency_value,
        start_date=medication_in.start_date,
        end_date=medication_in.end_date,
        is_long_term=medication_in.is_long_term,
        is_prescription=medication_in.is_prescription,
        notes=medication_in.notes,
    )
    db.add(medication)
    db.commit()
    db.refresh(medication)
    return medication


def get_medication_by_id(db: Session, user: User, medication_id: int) -> Optional[Medication]:
    return db.query(Medication).filter(
        and_(Medication.id == medication_id, Medication.user_id == user.id)
    ).first()


def get_medications(
    db: Session,
    user: User,
    is_active: Optional[bool] = None,
    is_prescription: Optional[bool] = None,
    skip: int = 0,
    limit: int = 100,
) -> List[Medication]:
    query = db.query(Medication).filter(Medication.user_id == user.id)
    
    if is_active is not None:
        query = query.filter(Medication.is_active == is_active)
    if is_prescription is not None:
        query = query.filter(Medication.is_prescription == is_prescription)
    
    return query.order_by(Medication.created_at.desc()).offset(skip).limit(limit).all()


def update_medication(
    db: Session, user: User, medication_id: int, medication_in: MedicationUpdate
) -> Medication:
    medication = get_medication_by_id(db, user, medication_id)
    if not medication:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用药记录不存在",
        )
    
    update_data = medication_in.model_dump(exclude_unset=True)
    
    changing_is_long_term = "is_long_term" in update_data
    new_is_long_term = update_data.get("is_long_term", medication.is_long_term)
    
    if changing_is_long_term:
        if not new_is_long_term:
            if "end_date" not in update_data:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="改为非长期用药时必须同时填写结束日期",
                )
            if update_data.get("end_date") is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="非长期用药必须设置结束日期",
                )
        else:
            if "end_date" in update_data and update_data.get("end_date") is not None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="长期用药无需设置结束日期",
                )
    
    new_end_date = update_data.get("end_date", medication.end_date)
    new_start_date = update_data.get("start_date", medication.start_date)
    
    if new_end_date and new_start_date and new_end_date <= new_start_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="结束日期必须晚于开始日期",
        )
    
    for field, value in update_data.items():
        setattr(medication, field, value)
    
    db.commit()
    db.refresh(medication)
    return medication


def delete_medication(db: Session, user: User, medication_id: int) -> None:
    medication = get_medication_by_id(db, user, medication_id)
    if not medication:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用药记录不存在",
        )
    db.delete(medication)
    db.commit()


def create_check_in(
    db: Session, user: User, check_in_in: MedicationCheckInCreate
) -> MedicationCheckIn:
    medication = get_medication_by_id(db, user, check_in_in.medication_id)
    if not medication:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用药记录不存在",
        )
    
    existing_check_in = db.query(MedicationCheckIn).filter(
        and_(
            MedicationCheckIn.medication_id == check_in_in.medication_id,
            MedicationCheckIn.user_id == user.id,
            func.date(MedicationCheckIn.check_in_date) == func.date(check_in_in.check_in_date),
        )
    ).first()
    
    if existing_check_in:
        existing_check_in.actual_taken_time = check_in_in.actual_taken_time
        existing_check_in.is_taken = check_in_in.is_taken
        existing_check_in.notes = check_in_in.notes
        db.commit()
        db.refresh(existing_check_in)
        return existing_check_in
    
    check_in = MedicationCheckIn(
        medication_id=check_in_in.medication_id,
        user_id=user.id,
        check_in_date=check_in_in.check_in_date,
        actual_taken_time=check_in_in.actual_taken_time,
        is_taken=check_in_in.is_taken,
        notes=check_in_in.notes,
    )
    db.add(check_in)
    db.commit()
    db.refresh(check_in)
    return check_in


def get_check_ins(
    db: Session,
    user: User,
    medication_id: Optional[int] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    skip: int = 0,
    limit: int = 100,
) -> List[MedicationCheckIn]:
    query = db.query(MedicationCheckIn).filter(MedicationCheckIn.user_id == user.id)
    
    if medication_id is not None:
        query = query.filter(MedicationCheckIn.medication_id == medication_id)
    if start_date is not None:
        query = query.filter(MedicationCheckIn.check_in_date >= start_date)
    if end_date is not None:
        query = query.filter(MedicationCheckIn.check_in_date <= end_date)
    
    return query.order_by(MedicationCheckIn.check_in_date.desc()).offset(skip).limit(limit).all()


def get_weekly_medication_days(start_weekday: int, frequency_value: int) -> List[int]:
    if frequency_value == 1:
        return [start_weekday]
    elif frequency_value == 2:
        return [start_weekday, (start_weekday + 3) % 7]
    elif frequency_value == 3:
        return [start_weekday, (start_weekday + 2) % 7, (start_weekday + 4) % 7]
    elif frequency_value == 4:
        return [start_weekday, (start_weekday + 1) % 7, (start_weekday + 3) % 7, (start_weekday + 5) % 7]
    elif frequency_value == 5:
        return [start_weekday, (start_weekday + 1) % 7, (start_weekday + 2) % 7, (start_weekday + 4) % 7, (start_weekday + 5) % 7]
    elif frequency_value == 6:
        return [d for d in range(7) if d != (start_weekday + 3) % 7]
    else:
        return list(range(7))


def should_take_on_date(medication: Medication, target_date: datetime) -> bool:
    if medication.frequency_type == FrequencyType.DAILY:
        return True
    
    med_start = medication.start_date.date()
    target = target_date.date()
    
    if target < med_start:
        return False
    
    if not medication.is_long_term and medication.end_date:
        if target > medication.end_date.date():
            return False
    
    start_weekday = medication.start_date.weekday()
    target_weekday = target_date.weekday()
    medication_days = get_weekly_medication_days(start_weekday, medication.frequency_value)
    
    return target_weekday in medication_days


def calculate_planned_days(
    medication: Medication, query_start: datetime, query_end: datetime
) -> int:
    med_start_date = medication.start_date.date()
    if medication.is_long_term:
        med_end_date = query_end.date()
    else:
        med_end_date = medication.end_date.date() if medication.end_date else query_end.date()
    
    period_start = max(med_start_date, query_start.date())
    period_end = min(med_end_date, query_end.date())
    
    if period_start > period_end:
        return 0
    
    if medication.frequency_type == FrequencyType.DAILY:
        return (period_end - period_start).days + 1
    
    start_weekday = medication.start_date.weekday()
    medication_days = get_weekly_medication_days(start_weekday, medication.frequency_value)
    
    count = 0
    current = period_start
    while current <= period_end:
        if current.weekday() in medication_days:
            count += 1
        current += timedelta(days=1)
    
    return count


def calculate_compliance(
    db: Session, user: User, medication_id: int, start_date: datetime, end_date: datetime
) -> Tuple[int, int, float]:
    medication = get_medication_by_id(db, user, medication_id)
    if not medication:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用药记录不存在",
        )
    
    planned_days = calculate_planned_days(medication, start_date, end_date)
    
    if planned_days == 0:
        return 0, 0, 0.0
    
    actual_days = db.query(func.date(MedicationCheckIn.check_in_date)).filter(
        and_(
            MedicationCheckIn.medication_id == medication_id,
            MedicationCheckIn.user_id == user.id,
            MedicationCheckIn.is_taken == True,
            MedicationCheckIn.check_in_date >= start_date,
            MedicationCheckIn.check_in_date <= end_date,
        )
    ).distinct().count()
    
    compliance_rate = round((actual_days / planned_days) * 100, 2) if planned_days > 0 else 0.0
    return planned_days, actual_days, compliance_rate


def get_active_medications_for_period(
    db: Session, user: User, start_date: datetime, end_date: datetime
) -> List[Medication]:
    return db.query(Medication).filter(
        and_(
            Medication.user_id == user.id,
            Medication.is_active == True,
            Medication.start_date <= end_date,
            or_(
                Medication.is_long_term == True,
                and_(Medication.is_long_term == False, Medication.end_date >= start_date),
            ),
        )
    ).all()


def get_medications_overlapping_with_vital_records(
    db: Session, user: User, vital_records: List[DailyRecord]
) -> List[Medication]:
    if not vital_records:
        return []
    
    vital_dates = [record.record_date.date() for record in vital_records]
    min_vital_date = min(vital_dates)
    max_vital_date = max(vital_dates)
    
    all_active_meds = get_active_medications_for_period(
        db, user,
        datetime.combine(min_vital_date, datetime.min.time()),
        datetime.combine(max_vital_date, datetime.max.time())
    )
    
    overlapping_meds = []
    for med in all_active_meds:
        med_start_date = med.start_date.date()
        if med.is_long_term:
            med_end_date = max_vital_date
        else:
            med_end_date = med.end_date.date() if med.end_date else max_vital_date
        
        for vital_date in vital_dates:
            if med_start_date <= vital_date <= med_end_date:
                overlapping_meds.append(med)
                break
    
    return overlapping_meds


def get_vital_signs_with_medications(
    db: Session,
    user: User,
    metric: str,
    start_date: datetime,
    end_date: datetime,
):
    metric_column_map = {
        "weight": DailyRecord.weight,
        "systolic": DailyRecord.systolic,
        "diastolic": DailyRecord.diastolic,
        "blood_sugar": DailyRecord.blood_sugar,
    }
    
    if metric not in metric_column_map:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支持的指标: {metric}",
        )
    
    vital_records = (
        db.query(DailyRecord)
        .filter(
            and_(
                DailyRecord.user_id == user.id,
                DailyRecord.record_date >= start_date,
                DailyRecord.record_date <= end_date,
                metric_column_map[metric].isnot(None),
            )
        )
        .order_by(DailyRecord.record_date)
        .all()
    )
    
    active_medications = get_medications_overlapping_with_vital_records(db, user, vital_records)
    
    return vital_records, active_medications


def get_medication_reminders(db: Session, user: User, target_date: datetime) -> List[dict]:
    today_start = datetime.combine(target_date.date(), datetime.min.time())
    today_end = datetime.combine(target_date.date(), datetime.max.time())
    
    active_medications = db.query(Medication).filter(
        and_(
            Medication.user_id == user.id,
            Medication.is_active == True,
            Medication.start_date <= today_end,
            or_(
                Medication.is_long_term == True,
                and_(Medication.is_long_term == False, Medication.end_date >= today_start),
            ),
        )
    ).all()
    
    reminders = []
    for med in active_medications:
        if not should_take_on_date(med, target_date):
            continue
        
        check_in = db.query(MedicationCheckIn).filter(
            and_(
                MedicationCheckIn.medication_id == med.id,
                MedicationCheckIn.user_id == user.id,
                func.date(MedicationCheckIn.check_in_date) == target_date.date(),
                MedicationCheckIn.is_taken == True,
            )
        ).first()
        
        reminders.append({
            "medication_id": med.id,
            "medication_name": med.name,
            "dosage": med.dosage,
            "frequency_type": med.frequency_type,
            "frequency_value": med.frequency_value,
            "is_checked_in": check_in is not None,
            "last_check_in_time": check_in.actual_taken_time if check_in else None,
        })
    
    return reminders
