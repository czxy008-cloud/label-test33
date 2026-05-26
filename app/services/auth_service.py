from datetime import timedelta
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models import User
from app.schemas.schemas import UserRegister, UserLogin, UserLoginWithCode
from app.utils.security import hash_password, verify_password, create_access_token
from app.utils.email import verify_code, generate_verification_code, save_verification_code, send_verification_email
from app.config import settings


def send_code(db: Session, email: str, purpose: str) -> dict:
    code = generate_verification_code()
    save_verification_code(db, email, code, purpose)
    success = send_verification_email(email, code, purpose)
    if not success:
        return {"message": "验证码生成成功，但邮件发送失败，请检查邮箱配置或稍后重试"}
    return {"message": "验证码已发送，请查收邮件"}


def register_user(db: Session, user_in: UserRegister) -> User:
    existing_user = db.query(User).filter(User.email == user_in.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该邮箱已被注册",
        )

    if not verify_code(db, user_in.email, user_in.code, "register"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="验证码无效或已过期",
        )

    user = User(
        email=user_in.email,
        hashed_password=hash_password(user_in.password),
        nickname=user_in.nickname,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def login_user(db: Session, login_in: UserLogin) -> dict:
    user = db.query(User).filter(User.email == login_in.email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="邮箱或密码错误",
        )
    if not verify_password(login_in.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="邮箱或密码错误",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户已被禁用",
        )

    if login_in.remember_me:
        expires_delta = timedelta(days=settings.REMEMBER_ME_EXPIRE_DAYS)
    else:
        expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    access_token = create_access_token(
        data={"sub": str(user.id)},
        expires_delta=expires_delta,
    )
    return {"access_token": access_token, "token_type": "bearer"}


def login_with_code(db: Session, login_in: UserLoginWithCode) -> dict:
    user = db.query(User).filter(User.email == login_in.email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="该邮箱未注册",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户已被禁用",
        )

    if not verify_code(db, login_in.email, login_in.code, "login"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="验证码无效或已过期",
        )

    if login_in.remember_me:
        expires_delta = timedelta(days=settings.REMEMBER_ME_EXPIRE_DAYS)
    else:
        expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    access_token = create_access_token(
        data={"sub": str(user.id)},
        expires_delta=expires_delta,
    )
    return {"access_token": access_token, "token_type": "bearer"}