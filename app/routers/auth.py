from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.schemas import (
    UserRegister,
    UserLogin,
    UserLoginWithCode,
    UserOut,
    SendCodeRequest,
    Token,
)
from app.utils.security import get_current_user
from app.services.auth_service import send_code, register_user, login_user, login_with_code

router = APIRouter(prefix="/api/auth", tags=["认证"])


@router.post("/send-code", summary="发送验证码")
def send_verification_code(request: SendCodeRequest, db: Session = Depends(get_db)):
    return send_code(db, request.email, request.purpose)


@router.post("/register", response_model=UserOut, summary="用户注册")
def register(user_in: UserRegister, db: Session = Depends(get_db)):
    return register_user(db, user_in)


@router.post("/login", response_model=Token, summary="密码登录")
def login(login_in: UserLogin, db: Session = Depends(get_db)):
    return login_user(db, login_in)


@router.post("/login-code", response_model=Token, summary="验证码登录")
def login_code(login_in: UserLoginWithCode, db: Session = Depends(get_db)):
    return login_with_code(db, login_in)


@router.get("/me", response_model=UserOut, summary="获取当前用户信息")
def read_current_user(current_user=Depends(get_current_user)):
    return current_user