import random
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from app.config import settings
from app.models import VerificationCode


def generate_verification_code() -> str:
    return "".join([str(random.randint(0, 9)) for _ in range(6)])


def save_verification_code(db: Session, email: str, code: str, purpose: str) -> VerificationCode:
    db.query(VerificationCode).filter(
        VerificationCode.email == email,
        VerificationCode.purpose == purpose,
        VerificationCode.used == False,
    ).update({VerificationCode.used: True})

    record = VerificationCode(
        email=email,
        code=code,
        purpose=purpose,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=settings.VERIFICATION_CODE_EXPIRE_MINUTES),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def verify_code(db: Session, email: str, code: str, purpose: str) -> bool:
    record = (
        db.query(VerificationCode)
        .filter(
            VerificationCode.email == email,
            VerificationCode.code == code,
            VerificationCode.purpose == purpose,
            VerificationCode.used == False,
        )
        .first()
    )
    if not record:
        return False
    if record.expires_at < datetime.now(timezone.utc):
        return False
    record.used = True
    db.commit()
    return True


def send_verification_email(email: str, code: str, purpose: str) -> bool:
    purpose_text = "注册" if purpose == "register" else "登录"
    subject = f"健康追踪系统 - {purpose_text}验证码"
    body = f"""
    <html>
      <body>
        <h2>您好，</h2>
        <p>您正在进行{purpose_text}操作，验证码为：</p>
        <h1 style="font-size: 32px; color: #2563eb;">{code}</h1>
        <p>该验证码将在 {settings.VERIFICATION_CODE_EXPIRE_MINUTES} 分钟后失效，请勿泄露给他人。</p>
        <p>如果这不是您本人操作，请忽略此邮件。</p>
        <br>
        <p>此致，</p>
        <p>健康追踪系统</p>
      </body>
    </html>
    """

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = settings.SMTP_FROM
        msg["To"] = email
        msg.attach(MIMEText(body, "html", "utf-8"))

        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
        return True
    except Exception:
        return False