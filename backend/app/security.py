import hashlib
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
LINK_HOURS = 24


def hash_password(pw: str) -> str:
    with _two:
        return _ph.hash(pw)


def verify_password(pw: str, hashed: str) -> bool:
    try:
        with _two:
            return _ph.verify(hashed, pw)
    except (VerifyMismatchError, Exception):
        return False


def password_mark(user) -> str:
    """Part of everything signed for this user. A new password has another mark, so whatever was signed before stops working."""
    return hashlib.sha256(user.password_hash.encode()).hexdigest()[:16]


def _sign(user, use: str, minutes: int, **more) -> str:
    exp = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    return jwt.encode({"sub": str(user.id), "role": user.role, "use": use, "pw": password_mark(user), "exp": exp, "jti": secrets.token_hex(8)} | more,
                      get_settings().secret_key, algorithm=ALGO)


def create_token(user) -> str:
    return _sign(user, "session", get_settings().access_token_minutes)


def create_password_key(user) -> str:
    """Lets its holder choose a new password, once: using it changes the mark it carries. The page shows the address it is for."""
    return _sign(user, "new-password", 60 * LINK_HOURS, email=user.email)


def decode_token(token: str, use: str = "session") -> dict | None:
    """What a token says, if it was signed here for this use and is still in time. Whether its password mark is the user's is for the caller to check."""
    try:
        said = jwt.decode(token, get_settings().secret_key, algorithms=[ALGO])
    except jwt.PyJWTError:
        return None
    return said if said.get("use") == use else None
