import hashlib
import hmac
import os
import time

MAX_FAILS = 5
LOCK_SECONDS = 300
FAILS: dict[str, tuple[int, float]] = {}  # tên đăng nhập -> (số lần sai, lúc sai gần nhất)


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or os.urandom(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"{salt.hex()}:{digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    salt = bytes.fromhex(stored.split(":")[0])
    return hmac.compare_digest(hash_password(password, salt), stored)


def is_locked(username: str) -> bool:
    count, last = FAILS.get(username, (0, 0.0))
    if count < MAX_FAILS:
        return False
    if time.monotonic() - last < LOCK_SECONDS:
        return True
    FAILS.pop(username, None)
    return False


def record_failure(username: str) -> None:
    count, _ = FAILS.get(username, (0, 0.0))
    FAILS[username] = (count + 1, time.monotonic())


def clear_failures(username: str) -> None:
    FAILS.pop(username, None)
