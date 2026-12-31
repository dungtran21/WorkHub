import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from getpass import getpass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.infrastructure.db.models.common import AuthBase, User
from app.infrastructure.db.session import engine
from app.infrastructure.security.password import hash_password

AuthBase.metadata.create_all(engine)

username = input("Tên đăng nhập: ").strip().lower()
full_name = input("Họ tên: ").strip()
password = getpass("Mật khẩu (ít nhất 8 ký tự): ")
if not username or not full_name or len(password) < 8:
    raise SystemExit("Thiếu thông tin hoặc mật khẩu quá ngắn")

with Session(engine) as session:
    user = session.scalar(select(User).where(User.username == username))
    if user is None:
        user = User(username=username)
        session.add(user)
    user.full_name = full_name
    user.password_hash = hash_password(password)
    session.commit()
print("Đã lưu tài khoản", username)
