from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.schemas import (
    MedicationCreate,
    MedicationUpdate,
    MedicationOut,
    MedicationCheckInCreate,
    MedicationCheckInOut,
    MedicationComplianceStats,
    VitalSignsWithMedications,
    TrendPoint,
    MedicationReminder,
)
from app.utils.security import get_current_user
from app.services.medication_service import (
    create_medication,
    get_medication_by_id,
    get_medications,
    update_medication,
    delete_medication,
    create_check_in,
    get_check_ins,
    calculate_compliance,
    get_vital_signs_with_medications,
    get_medication_reminders,
)
from app.models import User

router = APIRouter(prefix="/api/medication", tags=["用药与补剂管理"])


@router.post("", response_model=MedicationOut, summary="添加用药/补剂记录")
def add_medication(
    medication_in: MedicationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_medication(db, current_user, medication_in)


@router.get("", response_model=List[MedicationOut], summary="查询用药/补剂记录列表")
def list_medications(
    is_active: Optional[bool] = Query(None, description="是否仅显示活跃记录"),
    is_prescription: Optional[bool] = Query(None, description="是否仅显示处方药"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_medications(db, current_user, is_active, is_prescription, skip, limit)


@router.get("/{medication_id}", response_model=MedicationOut, summary="获取单条用药/补剂详情")
def get_medication(
    medication_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    medication = get_medication_by_id(db, current_user, medication_id)
    if not medication:
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用药记录不存在",
        )
    return medication


@router.put("/{medication_id}", response_model=MedicationOut, summary="更新用药/补剂记录")
def update_medication_record(
    medication_id: int,
    medication_in: MedicationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return update_medication(db, current_user, medication_id, medication_in)


@router.delete("/{medication_id}", summary="删除用药/补剂记录")
def delete_medication_record(
    medication_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    delete_medication(db, current_user, medication_id)
    return {"message": "删除成功"}


@router.post("/check-in", response_model=MedicationCheckInOut, summary="用药打卡")
def add_check_in(
    check_in_in: MedicationCheckInCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_check_in(db, current_user, check_in_in)


@router.get("/check-in/list", response_model=List[MedicationCheckInOut], summary="查询打卡记录")
def list_check_ins(
    medication_id: Optional[int] = Query(None, description="用药记录ID，不填则查询所有"),
    start_date: Optional[datetime] = Query(None, description="开始日期"),
    end_date: Optional[datetime] = Query(None, description="结束日期"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_check_ins(db, current_user, medication_id, start_date, end_date, skip, limit)


@router.get("/{medication_id}/compliance", response_model=MedicationComplianceStats, summary="用药依从性统计")
def get_medication_compliance(
    medication_id: int,
    start_date: datetime = Query(..., description="统计开始日期"),
    end_date: datetime = Query(..., description="统计结束日期"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    planned_days, actual_days, compliance_rate = calculate_compliance(
        db, current_user, medication_id, start_date, end_date
    )
    medication = get_medication_by_id(db, current_user, medication_id)
    return {
        "medication_id": medication_id,
        "medication_name": medication.name,
        "start_date": start_date,
        "end_date": end_date,
        "planned_days": planned_days,
        "actual_days": actual_days,
        "compliance_rate": compliance_rate,
    }


@router.get("/vital-signs/with-medications", response_model=VitalSignsWithMedications, summary="体征趋势-用药关联查询")
def get_vital_signs_trend_with_medications(
    metric: str = Query(..., description="体征指标: weight/systolic/diastolic/blood_sugar"),
    start_date: datetime = Query(..., description="开始日期"),
    end_date: datetime = Query(..., description="结束日期"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    vital_records, active_medications = get_vital_signs_with_medications(
        db, current_user, metric, start_date, end_date
    )
    
    metric_column_map = {
        "weight": ("weight", None),
        "systolic": ("systolic", None),
        "diastolic": ("diastolic", None),
        "blood_sugar": ("blood_sugar", None),
    }
    
    trend_data = []
    for record in vital_records:
        value = getattr(record, metric)
        trend_data.append(
            TrendPoint(
                date=record.record_date.strftime("%Y-%m-%d"),
                value=float(value) if value is not None else None,
                is_abnormal=record.is_abnormal,
            )
        )
    
    from app.schemas.schemas import TrendPeriod
    return {
        "metric": metric,
        "period": TrendPeriod.MONTH,
        "data": trend_data,
        "active_medications": active_medications,
    }


@router.get("/reminders/today", response_model=List[MedicationReminder], summary="获取今日用药提醒")
def get_today_medication_reminders(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    today = datetime.now()
    return get_medication_reminders(db, current_user, today)
