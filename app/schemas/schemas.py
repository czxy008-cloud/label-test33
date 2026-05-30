from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator
from datetime import datetime
from typing import Optional, List
from enum import Enum


class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=50)
    code: str = Field(..., pattern=r"^\d{6}$")
    nickname: Optional[str] = Field(None, max_length=50)


class UserLogin(BaseModel):
    email: EmailStr
    password: str
    remember_me: bool = False


class UserLoginWithCode(BaseModel):
    email: EmailStr
    code: str = Field(..., pattern=r"^\d{6}$")
    remember_me: bool = False


class UserOut(BaseModel):
    id: int
    email: EmailStr
    nickname: Optional[str]
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class SendCodeRequest(BaseModel):
    email: EmailStr
    purpose: str = Field(..., pattern=r"^(register|login)$")


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class DailyRecordCreate(BaseModel):
    record_date: datetime
    weight: Optional[float] = Field(None, gt=0, lt=500)
    systolic: Optional[int] = Field(None, gt=0, lt=300)
    diastolic: Optional[int] = Field(None, gt=0, lt=200)
    blood_sugar: Optional[float] = Field(None, gt=0, lt=40)


class DailyRecordOut(BaseModel):
    id: int
    user_id: int
    record_date: datetime
    weight: Optional[float]
    systolic: Optional[int]
    diastolic: Optional[int]
    blood_sugar: Optional[float]
    is_abnormal: bool
    abnormal_notes: Optional[str]

    model_config = {"from_attributes": True}


class DailyRecordBatchImport(BaseModel):
    records: List[DailyRecordCreate]


class ExerciseCreate(BaseModel):
    exercise_type: str = Field(..., max_length=50)
    duration_minutes: int = Field(..., gt=0)
    calories_burned: Optional[float] = Field(None, gt=0)
    exercise_date: datetime
    notes: Optional[str] = None


class ExerciseOut(BaseModel):
    id: int
    user_id: int
    exercise_type: str
    duration_minutes: int
    calories_burned: Optional[float]
    exercise_date: datetime
    notes: Optional[str]

    model_config = {"from_attributes": True}


class TrendPeriod(str, Enum):
    WEEK = "week"
    MONTH = "month"


class TrendPoint(BaseModel):
    date: str
    value: Optional[float]
    is_abnormal: bool


class TrendData(BaseModel):
    metric: str
    period: TrendPeriod
    data: List[TrendPoint]


class TrendSummary(BaseModel):
    metric: str
    period: TrendPeriod
    avg: Optional[float]
    min: Optional[float]
    max: Optional[float]
    latest: Optional[float]
    abnormal_count: int
    data: List[TrendPoint]


class HealthGoalCreate(BaseModel):
    weight_min: Optional[float] = Field(None, gt=0, lt=500)
    weight_max: Optional[float] = Field(None, gt=0, lt=500)
    systolic_min: Optional[int] = Field(None, gt=0, lt=300)
    systolic_max: Optional[int] = Field(None, gt=0, lt=300)
    diastolic_min: Optional[int] = Field(None, gt=0, lt=200)
    diastolic_max: Optional[int] = Field(None, gt=0, lt=200)
    blood_sugar_min: Optional[float] = Field(None, gt=0, lt=40)
    blood_sugar_max: Optional[float] = Field(None, gt=0, lt=40)
    alert_threshold_days: int = Field(3, ge=1, le=30)
    deadline: datetime
    start_date: datetime

    @field_validator("deadline")
    def deadline_must_be_future(cls, v):
        if v <= datetime.now(v.tzinfo) if v.tzinfo else v <= datetime.now():
            raise ValueError("截止日期必须是未来日期")
        return v


class HealthGoalUpdate(BaseModel):
    weight_min: Optional[float] = Field(None, gt=0, lt=500)
    weight_max: Optional[float] = Field(None, gt=0, lt=500)
    systolic_min: Optional[int] = Field(None, gt=0, lt=300)
    systolic_max: Optional[int] = Field(None, gt=0, lt=300)
    diastolic_min: Optional[int] = Field(None, gt=0, lt=200)
    diastolic_max: Optional[int] = Field(None, gt=0, lt=200)
    blood_sugar_min: Optional[float] = Field(None, gt=0, lt=40)
    blood_sugar_max: Optional[float] = Field(None, gt=0, lt=40)
    alert_threshold_days: Optional[int] = Field(None, ge=1, le=30)
    deadline: Optional[datetime] = None
    is_active: Optional[bool] = None


class HealthGoalOut(BaseModel):
    id: int
    user_id: int
    weight_min: Optional[float]
    weight_max: Optional[float]
    systolic_min: Optional[int]
    systolic_max: Optional[int]
    diastolic_min: Optional[int]
    diastolic_max: Optional[int]
    blood_sugar_min: Optional[float]
    blood_sugar_max: Optional[float]
    alert_threshold_days: int
    deadline: datetime
    start_date: datetime
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MetricDeviation(BaseModel):
    metric: str
    current_value: Optional[float]
    target_min: Optional[float]
    target_max: Optional[float]
    deviation_percent: Optional[float]
    is_within_range: bool
    unit: str


class HealthGoalAlertOut(BaseModel):
    id: int
    goal_id: int
    metric: str
    alert_type: str
    consecutive_days: int
    message: str
    is_resolved: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class GoalProgress(BaseModel):
    goal_id: Optional[int]
    total_days: int
    achieved_days: int
    progress_percent: float
    metric_deviations: List[MetricDeviation]
    active_alerts: List[HealthGoalAlertOut]


class DailyRecordOutWithAlerts(DailyRecordOut):
    has_alert: bool = False
    alert_messages: List[str] = []


class GoalCompletionStats(BaseModel):
    period: TrendPeriod
    metric: str
    total_days: int
    in_range_days: int
    compliance_rate: float


class GoalCompletionStatsResponse(BaseModel):
    period: TrendPeriod
    stats: List[GoalCompletionStats]


class FrequencyType(str, Enum):
    DAILY = "daily"
    WEEKLY = "weekly"


class MedicationCreate(BaseModel):
    name: str = Field(..., max_length=200)
    dosage: str = Field(..., max_length=50)
    frequency_type: FrequencyType
    frequency_value: int = Field(1, ge=1, le=7)
    start_date: datetime
    end_date: Optional[datetime] = None
    is_long_term: bool = False
    is_prescription: bool = False
    notes: Optional[str] = None

    @model_validator(mode="after")
    def validate_medication_dates(self):
        if self.is_long_term:
            if self.end_date is not None:
                raise ValueError("长期用药无需设置结束日期")
        else:
            if self.end_date is None:
                raise ValueError("非长期用药必须设置结束日期")
            if self.end_date <= self.start_date:
                raise ValueError("结束日期必须晚于开始日期")
        return self


class MedicationUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=200)
    dosage: Optional[str] = Field(None, max_length=50)
    frequency_type: Optional[FrequencyType] = None
    frequency_value: Optional[int] = Field(None, ge=1, le=7)
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    is_long_term: Optional[bool] = None
    is_prescription: Optional[bool] = None
    notes: Optional[str] = None
    is_active: Optional[bool] = None

    @model_validator(mode="after")
    def validate_update_dates(self):
        changing_is_long_term = "is_long_term" in self.model_fields_set
        
        if changing_is_long_term:
            if self.is_long_term:
                if "end_date" in self.model_fields_set and self.end_date is not None:
                    raise ValueError("长期用药无需设置结束日期")
            else:
                if "end_date" not in self.model_fields_set:
                    raise ValueError("改为非长期用药时必须同时填写结束日期")
                if self.end_date is None:
                    raise ValueError("非长期用药必须设置结束日期")
        
        if self.end_date is not None and self.start_date is not None:
            if self.end_date <= self.start_date:
                raise ValueError("结束日期必须晚于开始日期")
        return self


class MedicationOut(BaseModel):
    id: int
    user_id: int
    name: str
    dosage: str
    frequency_type: FrequencyType
    frequency_value: int
    start_date: datetime
    end_date: Optional[datetime]
    is_long_term: bool
    is_prescription: bool
    notes: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MedicationCheckInCreate(BaseModel):
    medication_id: int
    check_in_date: datetime
    actual_taken_time: datetime
    is_taken: bool = True
    notes: Optional[str] = None


class MedicationCheckInOut(BaseModel):
    id: int
    medication_id: int
    user_id: int
    check_in_date: datetime
    actual_taken_time: datetime
    is_taken: bool
    notes: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class MedicationComplianceStats(BaseModel):
    medication_id: int
    medication_name: str
    start_date: datetime
    end_date: datetime
    planned_days: int
    actual_days: int
    compliance_rate: float


class MedicationWithVitalSigns(BaseModel):
    medication: MedicationOut
    vital_signs_data: List[TrendPoint]


class VitalSignsWithMedications(BaseModel):
    metric: str
    period: TrendPeriod
    data: List[TrendPoint]
    active_medications: List[MedicationOut]


class MedicationReminder(BaseModel):
    medication_id: int
    medication_name: str
    dosage: str
    frequency_type: FrequencyType
    frequency_value: int
    is_checked_in: bool = False
    last_check_in_time: Optional[datetime] = None