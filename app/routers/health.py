from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, UploadFile, File, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.schemas import (
    DailyRecordCreate,
    DailyRecordOut,
    DailyRecordOutWithAlerts,
    ExerciseCreate,
    ExerciseOut,
)
from app.utils.security import get_current_user
from app.services.health_service import (
    create_daily_record,
    batch_import_csv,
    get_daily_records,
    get_daily_records_with_alerts,
    create_exercise,
    get_exercises,
)
from app.models import User

router = APIRouter(prefix="/api/health", tags=["健康数据"])


@router.post("/daily-record", response_model=DailyRecordOut, summary="录入每日体征数据")
def add_daily_record(
    record_in: DailyRecordCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_daily_record(db, current_user, record_in)


@router.post("/daily-record/import-csv", summary="批量导入CSV体征数据")
def import_csv_records(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return batch_import_csv(db, current_user, file)


@router.get("/daily-record", response_model=List[DailyRecordOutWithAlerts], summary="查询体征记录(含目标告警高亮)")
def list_daily_records(
    start_date: Optional[datetime] = Query(None, description="开始日期"),
    end_date: Optional[datetime] = Query(None, description="结束日期"),
    abnormal_only: bool = Query(False, description="仅显示异常记录"),
    alert_only: bool = Query(False, description="仅显示有目标告警的记录"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_daily_records_with_alerts(db, current_user, start_date, end_date, abnormal_only, alert_only, skip, limit)


@router.post("/exercise", response_model=ExerciseOut, summary="录入运动记录")
def add_exercise(
    exercise_in: ExerciseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_exercise(db, current_user, exercise_in)


@router.get("/exercise", response_model=List[ExerciseOut], summary="查询运动记录")
def list_exercises(
    start_date: Optional[datetime] = Query(None, description="开始日期"),
    end_date: Optional[datetime] = Query(None, description="结束日期"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_exercises(db, current_user, start_date, end_date, skip, limit)