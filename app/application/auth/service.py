from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.infrastructure.db.models.common import User
from app.infrastructure.db.session import engine
from app.infrastructure.security.password import (clear_failures, is_locked,
                                                  record_failure,
                                                  verify_password)


@dataclass
class AuthResult:
    ok: bool
    username: str = ""
    full_name: str = ""
    error: str = ""
    status_code: int = 200


def authenticate_user(username: str, password: str) -> AuthResult:
    name = username.strip().lower()
    if is_locked(name):
        return AuthResult(
            ok=False,
            username=name,
            error="Sai quá nhiều lần. Thử lại sau 5 phút.",
            status_code=429,
        )

    with Session(engine) as session:
        user = session.scalar(select(User).where(User.username == name))
    if user is None or not verify_password(password, user.password_hash):
        record_failure(name)
        return AuthResult(
            ok=False,
            username=name,
            error="Sai tên đăng nhập hoặc mật khẩu.",
            status_code=401,
        )

    clear_failures(name)
    return AuthResult(ok=True, username=user.username, full_name=user.full_name)
