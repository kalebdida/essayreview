import os
import tempfile

_tmp = tempfile.mkdtemp(prefix="margin-test-")
os.environ["MARGIN_DATABASE_URL"] = os.environ.get("MARGIN_TEST_DATABASE_URL", f"sqlite:///{_tmp}/test.db")
os.environ["MARGIN_DATA_DIR"] = _tmp
os.environ["MARGIN_ENV"] = "test"
os.environ["MARGIN_SECRET_KEY"] = "test-secret-key-that-is-long-enough-123456"
os.environ["MARGIN_VECTOR_BACKEND"] = os.environ.get("MARGIN_TEST_VECTOR_BACKEND", "chroma")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


_n = [0]


def make_user(client, admin=False):
    _n[0] += 1
    email = f"user{_n[0]}@example.com"
    r = client.post("/api/auth/register", json={"email": email, "password": "password1234", "name": f"U{_n[0]}"})
    assert r.status_code == 200, r.text
    tok = r.json()["token"]
    client.cookies.clear()
    h = {"Authorization": f"Bearer {tok}"}
    if admin and r.json()["user"]["role"] != "admin":
        from app.db import SessionLocal
        from app.models import User
        db = SessionLocal()
        u = db.get(User, r.json()["user"]["id"])
        u.role = "admin"
        db.commit()
        db.close()
    return h


@pytest.fixture
def admin_h(client):
    return make_user(client, admin=True)


@pytest.fixture
def user_h(client):
    return make_user(client)


def ollama_ready(model=None) -> bool:
    import httpx
    try:
        names = [m["name"] for m in httpx.get("http://127.0.0.1:11434/api/tags", timeout=2).json()["models"]]
        return model is None or model in names
    except Exception:
        return False
