from fastapi import APIRouter, Depends
from pydantic import Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..deps import get_current_user
from ..inputs import Input
from ..llm.registry import active_model, get_provider
from ..models import User
from ..services import errors

router = APIRouter(prefix="/api", tags=["system"])


@router.get("/live")
def live(db: Session = Depends(get_db)):
    """For the hosting platform: website, API and database are up. The language model is reported by /health."""
    db.execute(text("SELECT 1"))
    return {"ok": True, "ai": {"hosted": True, "by": get_settings().hosted_name} if get_settings().hosted else {"hosted": False}}


@router.get("/health")
async def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    h = await get_provider().health()
    model = active_model(db)
    emb = get_settings().embedder[1]
    installed = h.get("models", [])
    return {"api": "ok", "database": "ok", "ai_runtime": "ok" if h["ok"] else "unavailable", "model": model,
            "model_installed": model in installed, "embedding_model": emb, "embedding_installed": any(n.split(":")[0] == emb.split(":")[0] for n in installed),
            "message": None if h["ok"] and model in installed else (h.get("error") or (f"{model} isn't offered by the AI service." if get_settings().hosted else f"Install the model with: ollama pull {model}"))}


class PageError(Input):
    page: str = Field(max_length=100, pattern=r"^/[\w/-]*$")
    kind: str = Field(max_length=60, pattern=r"^\w+$")
    at: str = Field(default="", max_length=1500)


@router.post("/page-error")
def page_error(body: PageError, user: User = Depends(get_current_user)):
    """A page broke in someone's browser. It says what kind of error and where in the program, but not whose essay was open."""
    errors.note(f"page {body.page}", body.kind, body.at)
    return {"ok": True}
