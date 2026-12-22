import secrets
import threading
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from .config import get_settings

# OWASP's recommended Argon2id settings. The library's default takes 64 MB per password, and a class signing in together
# crashed a 512 MB server. Two at a time for the same reason; the others wait a moment.
_ph = PasswordHasher(memory_cost=19456, time_cost=2, parallelism=1)
_two = threading.Semaphore(2)
ALGO = "HS256"


def hash_password(pw: str) -> str:
    with _two:
        return _ph.hash(pw)


def verify_password(pw: str, hashed: str) -> bool:
    try:
        with _two:
            return _ph.verify(hashed, pw)
    except (VerifyMismatchError, Exception):
        return False


def create_token(user_id: int, role: str) -> str:
    s = get_settings()
    exp = datetime.now(timezone.utc) + timedelta(minutes=s.access_token_minutes)
    return jwt.encode({"sub": str(user_id), "role": role, "exp": exp, "jti": secrets.token_hex(8)}, s.secret_key, algorithm=ALGO)


def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, get_settings().secret_key, algorithms=[ALGO])
    except jwt.PyJWTError:
        return None
