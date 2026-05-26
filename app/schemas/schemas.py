from pydantic import BaseModel, EmailStr, Field, field_validator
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