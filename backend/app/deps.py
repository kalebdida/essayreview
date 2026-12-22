from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from .db import get_db
from .models import User
from .security import decode_token

COOKIE_NAME = "margin_session"


def session_of(request: Request) -> dict | None:
    """What the signed token of a request says: the one in the header, or else the one in the cookie. main.py keeps it as request.state.session."""
    auth = request.headers.get("authorization", "")
    token = auth[7:] if auth.lower().startswith("bearer ") else ""
    return decode_token(token or request.cookies.get(COOKIE_NAME, ""))


def signed_in(request: Request) -> int:
    """The number of the user who is asking, without a look at the database."""
    if not request.state.session:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not signed in, or the session has expired")
    return int(request.state.session["sub"])


def get_current_user(user_id: int = Depends(signed_in), db: Session = Depends(get_db)) -> User:
    user = db.get(User, user_id)
    if not user or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Account unavailable")
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Administrator access required")
    return user
