import re
import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..deps import COOKIE_NAME, get_current_user
from ..models import AppSetting, InviteCode, User
from ..security import create_token, hash_password, verify_password
from ..services.flags import flag_enabled
from ..services.quota import log, usage

router = APIRouter(prefix="/api/auth", tags=["auth"])
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class RegisterIn(BaseModel):
    email: str
    password: str = Field(min_length=10, max_length=200)
    name: str = Field(default="", max_length=120)
    invite_code: str | None = None
    setup_code: str | None = None


class LoginIn(BaseModel):
    email: str
    password: str


def user_out(u: User, db=None) -> dict:
    d = {"id": u.id, "email": u.email, "name": u.name, "role": u.role, "onboarded": u.onboarded, "plan": u.plan,
         "profile_consent": u.profile_consent, "preferences": u.preferences or {}, "created_at": u.created_at}
    if db is not None:
        d["usage"] = usage(db, u)
    return d


def _set_cookie(resp: Response, token: str):
    s = get_settings()
    resp.set_cookie(COOKIE_NAME, token, httponly=True, samesite="lax", secure=s.env == "production", max_age=s.access_token_minutes * 60, path="/")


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
    if not re.search(r"[A-Za-z]", body.password) or not re.search(r"\d", body.password):
        raise HTTPException(422, "Password must be at least 10 characters and include letters and numbers.")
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
    _set_cookie(resp, create_token(u.id, u.role))
    return {"user": user_out(u, db), "token": create_token(u.id, u.role)}


@router.post("/login")
def login(body: LoginIn, resp: Response, db: Session = Depends(get_db)):
    u = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    if not u or not verify_password(body.password, u.password_hash):
        raise HTTPException(401, "Incorrect email or password.")
    if not u.is_active:
        raise HTTPException(403, "This account has been deactivated.")
    u.last_login_at = datetime.now(timezone.utc)
    db.commit()
    tok = create_token(u.id, u.role)
    _set_cookie(resp, tok)
    return {"user": user_out(u, db), "token": tok}


@router.post("/logout")
def logout(resp: Response):
    resp.delete_cookie(COOKIE_NAME, path="/")
    return {"ok": True}


@router.get("/me")
def me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return user_out(user, db)


class PasswordIn(BaseModel):
    current_password: str
    new_password: str = Field(min_length=10)


@router.post("/password")
def change_password(body: PasswordIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(400, "Current password is incorrect.")
    user.password_hash = hash_password(body.new_password)
    db.commit()
    return {"ok": True}
