from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.schemas import (
    HealthGoalCreate,
    HealthGoalUpdate,
    HealthGoalOut,
    GoalProgress,
    HealthGoalAlertOut,
    GoalCompletionStatsResponse,
    TrendPeriod,
)
from app.utils.security import get_current_user
from app.services.health_goal_service import (
    create_health_goal,
    update_health_goal,
    get_health_goal,
    get_active_health_goal,
    get_all_health_goals,
    delete_health_goal,
    calculate_goal_progress,
    check_and_create_alerts,
    get_active_alerts,
    get_all_alerts,
    resolve_alert,
    calculate_goal_completion_stats,
)
from app.models import User

router = APIRouter(prefix="/api/health-goal", tags=["健康目标管理"])


@router.post("", response_model=HealthGoalOut, summary="创建健康目标")
def add_health_goal(
    goal_in: HealthGoalCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_health_goal(db, current_user, goal_in)


@router.get("/active", response_model=Optional[HealthGoalOut], summary="获取当前激活的健康目标")
def get_active_goal(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_active_health_goal(db, current_user)


@router.get("/active/progress", response_model=GoalProgress, summary="获取当前激活目标的进度")
def get_active_goal_progress(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    goal = get_active_health_goal(db, current_user)
    if not goal:
        return GoalProgress(
            goal_id=None,
            total_days=0,
            achieved_days=0,
            progress_percent=0.0,
            metric_deviations=[],
            active_alerts=[]
        )
    check_and_create_alerts(db, current_user, goal)
    return calculate_goal_progress(db, current_user, goal)


@router.get("/alerts/active", response_model=List[HealthGoalAlertOut], summary="获取活跃的目标偏离告警")
def list_active_alerts(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_active_alerts(db, current_user)


@router.get("/alerts", response_model=List[HealthGoalAlertOut], summary="获取所有告警记录")
def list_alerts(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_all_alerts(db, current_user, skip, limit)


@router.post("/alerts/{alert_id}/resolve", response_model=HealthGoalAlertOut, summary="标记告警为已解决")
def resolve_goal_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return resolve_alert(db, current_user, alert_id)


@router.get("/stats/completion", response_model=GoalCompletionStatsResponse, summary="目标完成度统计(按周/月)")
def get_goal_completion_stats(
    period: TrendPeriod = Query(default=TrendPeriod.WEEK, description="统计周期：week或month"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    goal = get_active_health_goal(db, current_user)
    if not goal:
        return GoalCompletionStatsResponse(period=period, stats=[])
    return calculate_goal_completion_stats(db, current_user, goal, period)


@router.get("", response_model=List[HealthGoalOut], summary="获取所有健康目标列表")
def list_goals(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_all_health_goals(db, current_user, skip, limit)


@router.get("/{goal_id}", response_model=HealthGoalOut, summary="获取指定健康目标")
def get_goal(
    goal_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_health_goal(db, current_user, goal_id)


@router.get("/{goal_id}/progress", response_model=GoalProgress, summary="获取目标达成进度")
def get_goal_progress(
    goal_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    goal = get_health_goal(db, current_user, goal_id)
    check_and_create_alerts(db, current_user, goal)
    return calculate_goal_progress(db, current_user, goal)


@router.put("/{goal_id}", response_model=HealthGoalOut, summary="更新健康目标")
def update_goal(
    goal_id: int,
    goal_in: HealthGoalUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return update_health_goal(db, current_user, goal_id, goal_in)


@router.delete("/{goal_id}", summary="删除健康目标")
def delete_goal(
    goal_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    delete_health_goal(db, current_user, goal_id)
    return {"message": "健康目标已删除"}
