from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..llm.registry import active_model, get_provider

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
