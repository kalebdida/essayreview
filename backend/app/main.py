import asyncio
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import get_settings
from .db import SessionLocal
from .deps import session_of
from .llm import hosted
from .routers import academy, admin, auth, content, essays, guide, knowledge, me, principles, projects, reviews, revising, supply, system
from .services import errors, queue, worker


@asynccontextmanager
async def lifespan(app: FastAPI):
    from .seed.bootstrap import bootstrap
    db = SessionLocal()
    try:
        bootstrap(db)
    finally:
        db.close()
    worker.start()
    warm = asyncio.create_task(queue.warm_up()) if settings.env != "test" else None
    async with hosted.connections():
        yield
    if warm:
        warm.cancel()
    worker.stop()


settings = get_settings()
app = FastAPI(title="MARGIN AI", version="0.1.0-beta", lifespan=lifespan,
              docs_url="/api/docs" if settings.env != "production" else None, openapi_url="/api/openapi.json" if settings.env != "production" else None)
app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

_hits: dict[str, deque] = defaultdict(deque)
STRICT = ("/api/auth/login", "/api/auth/register", "/api/auth/new-password")


@app.middleware("http")
async def security_mw(request: Request, call_next):
    ip = (settings.client_ip_header and request.headers.get(settings.client_ip_header)) or (request.client.host if request.client else "?")
    path = request.url.path
    request.state.session = session_of(request)
    # Signed-in students are counted one by one: a whole classroom can share one address.
    user = None if path in STRICT else request.state.session
    limit = 10 if path in STRICT else settings.rate_limit_per_minute
    key = f"user:{user['sub']}" if user else f"{ip}:{'auth' if path in STRICT else 'api'}"
    now = time.monotonic()
    q = _hits[key]
    while q and now - q[0] > 60:
        q.popleft()
    if settings.env != "test" and len(q) >= limit:
        return JSONResponse({"detail": "Too many requests. Please slow down."}, status_code=429)
    q.append(now)
    resp = await call_next(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "same-origin"
    if path.startswith("/api/") and path not in ("/api/docs", "/api/openapi.json"):
        resp.headers["Cache-Control"] = "no-store"
    return resp


@app.exception_handler(Exception)
def unforeseen(request: Request, e: Exception):
    errors.note(f"{request.method} {getattr(request.scope.get('route'), 'path', '?')}", type(e).__name__, errors.places(e))
    return JSONResponse({"detail": "Something went wrong on MARGIN's side. Please try again. If it keeps happening, tell the person who runs it."}, status_code=500)


for r in (auth, essays, guide, academy, reviews, revising, projects, knowledge, supply, principles, content, me, admin, system):
    app.include_router(r.router)
