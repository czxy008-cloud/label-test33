from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.schemas import TrendData, TrendSummary, TrendPeriod
from app.utils.security import get_current_user
from app.services.trend_service import get_trend_data, get_trend_summary, get_all_trends_summary
from app.models import User

router = APIRouter(prefix="/api/trend", tags=["趋势分析"])


@router.get("/{metric}", response_model=TrendData, summary="获取单指标趋势数据")
def trend_data(
    metric: str,
    period: TrendPeriod = Query(default=TrendPeriod.WEEK, description="统计周期：week或month"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return get_trend_data(db, current_user, metric, period)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{metric}/summary", response_model=TrendSummary, summary="获取单指标趋势统计摘要")
def trend_summary(
    metric: str,
    period: TrendPeriod = Query(default=TrendPeriod.WEEK, description="统计周期：week或month"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return get_trend_summary(db, current_user, metric, period)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("", summary="获取所有指标趋势统计摘要")
def all_trends_summary(
    period: TrendPeriod = Query(default=TrendPeriod.WEEK, description="统计周期：week或month"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_all_trends_summary(db, current_user, period)