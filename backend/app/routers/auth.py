import re
import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..deps import COOKIE_NAME, forget_session, get_current_user
from ..inputs import Input
from ..models import AppSetting, InviteCode, User
from ..security import create_token, decode_token, hash_password, password_mark, verify_password
from ..services.flags import flag_enabled
from ..services.quota import log, usage

router = APIRouter(prefix="/api/auth", tags=["auth"])
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class RegisterIn(Input):
    email: str
    password: str = Field(min_length=10, max_length=200)
    name: str = Field(default="", max_length=120)
    invite_code: str | None = None
    setup_code: str | None = None


class LoginIn(Input):
    email: str
    password: str


def user_out(u: User, db=None) -> dict:
    d = {"id": u.id, "email": u.email, "name": u.name, "role": u.role, "onboarded": u.onboarded, "plan": u.plan,
         "profile_consent": u.profile_consent, "preferences": u.preferences or {}, "created_at": u.created_at}
    if db is not None:
        d["usage"] = usage(db, u)
    return d


def _sign_in(resp: Response, u: User) -> str:
    s, token = get_settings(), create_token(u)
    resp.set_cookie(COOKIE_NAME, token, httponly=True, samesite="lax", secure=s.env == "production", max_age=s.access_token_minutes * 60, path="/")
    return token


def _strong_enough(password: str):
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        raise HTTPException(422, "Password must be at least 10 characters and include letters and numbers.")


def _set_password(db: Session, u: User, password: str):
    """Everyone who is signed in with the old password has to sign in again."""
    _strong_enough(password)
    u.password_hash = hash_password(password)
    db.commit()
    forget_session(u.id)


def invites_required(db) -> bool:
    row = db.get(AppSetting, "registration")
    return bool(row.value.get("require_invite")) if row else get_settings().require_invite_code


def waiting_for_owner(db) -> bool:
    """The first account runs the site. On a public address it must be the owner's: only the setup code opens it, and without one nobody can take it."""
    s = get_settings()
    return (bool(s.setup_code) or s.env == "production") and db.scalar(select(User.id).where(User.role == "admin").limit(1)) is None


@router.get("/config")
def auth_config(db: Session = Depends(get_db)):
    return {"registration_open": flag_enabled(db, "registration_open"), "invite_required": invites_required(db), "waiting_for_owner": waiting_for_owner(db)}


@router.post("/register")
def register(body: RegisterIn, resp: Response, db: Session = Depends(get_db)):
    if not flag_enabled(db, "registration_open"):
        raise HTTPException(403, "Registration is currently closed.")
    owner = waiting_for_owner(db)
    code = get_settings().setup_code
    if owner and not (code and secrets.compare_digest((body.setup_code or "").strip().encode(), code.strip().encode())):
        raise HTTPException(403, "MARGIN isn't open yet. Its owner needs to sign up first, with the setup word (MARGIN_SETUP_CODE).")
    email = body.email.strip().lower()
    if not EMAIL.match(email):
        raise HTTPException(422, "Enter a valid email address.")
    _strong_enough(body.password)
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "An account with this email already exists.")
    if invites_required(db) and not owner:
        code = db.scalar(select(InviteCode).where(InviteCode.code == (body.invite_code or "").strip()))
        if not code or code.uses_left <= 0:
            raise HTTPException(403, "A valid invitation code is required during this beta.")
        code.uses_left -= 1
    first = db.scalar(select(User.id).limit(1)) is None
    u = User(email=email, password_hash=hash_password(body.password), name=body.name.strip(), role="admin" if first or owner else "student")
    db.add(u)
    db.commit()
    log(db, u.id, "register")
    return {"user": user_out(u, db), "token": _sign_in(resp, u)}


@router.post("/login")
def login(body: LoginIn, resp: Response, db: Session = Depends(get_db)):
    u = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    if not u or not verify_password(body.password, u.password_hash):
        raise HTTPException(401, "Incorrect email or password.")
    if not u.is_active:
        raise HTTPException(403, "This account has been deactivated.")
    u.last_login_at = datetime.now(timezone.utc)
    db.commit()
    return {"user": user_out(u, db), "token": _sign_in(resp, u)}


@router.post("/logout")
def logout(resp: Response):
    resp.delete_cookie(COOKIE_NAME, path="/")
    return {"ok": True}


@router.get("/me")
def me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return user_out(user, db)


class PasswordIn(Input):
    current_password: str
    new_password: str = Field(min_length=10, max_length=200)


@router.post("/password")
def change_password(body: PasswordIn, resp: Response, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(400, "Current password is incorrect.")
    _set_password(db, user, body.new_password)
    return {"ok": True, "token": _sign_in(resp, user)}  # this device stays signed in


class NewPasswordIn(Input):
    key: str
    new_password: str = Field(min_length=10, max_length=200)


@router.post("/new-password")
def new_password(body: NewPasswordIn, resp: Response, db: Session = Depends(get_db)):
    """For someone who forgot their password and has a link from an administrator (POST /admin/users/{id}/password-link)."""
    said = decode_token(body.key, "new-password")
    u = db.get(User, int(said["sub"])) if said else None
    if not u or not u.is_active or said["pw"] != password_mark(u):
        raise HTTPException(410, "This link was used already or is too old. Ask for a new one.")
    _set_password(db, u, body.new_password)
    log(db, u.id, "new_password")
    return {"user": user_out(u, db), "token": _sign_in(resp, u)}
