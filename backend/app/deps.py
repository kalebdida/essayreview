from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from .db import SessionLocal, get_db
from .models import User
from .security import decode_token, password_mark

COOKIE_NAME = "margin_session"
_marks: dict[int, str] = {}  # user -> password mark, as last seen in the database; spares signed_in() a query


def session_of(request: Request) -> dict | None:
    """What the signed token of a request says: the one in the header, or else the one in the cookie. main.py keeps it as request.state.session."""
    auth = request.headers.get("authorization", "")
    token = auth[7:] if auth.lower().startswith("bearer ") else ""
    return decode_token(token or request.cookies.get(COOKIE_NAME, ""))


def forget_session(user_id: int):
    """After a new password, or when an account is switched off or deleted: the next request is checked against the database again."""
    _marks.pop(user_id, None)


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    said = request.state.session
    if not said:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not signed in, or the session has expired")
    user = db.get(User, int(said["sub"]))
    if not user or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Account unavailable")
    if said["pw"] != password_mark(user):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "The password was changed. Please sign in again.")
    return user


def signed_in(request: Request) -> int:
    """The number of the user who is asking, for an address that is asked again and again: only the first time takes a look at the database."""
    said = request.state.session
    if said and _marks.get(int(said["sub"])) == said["pw"]:
        return int(said["sub"])
    with SessionLocal() as db:
        user_id = get_current_user(request, db).id
    _marks[user_id] = said["pw"]
    return user_id


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Administrator access required")
    return user
