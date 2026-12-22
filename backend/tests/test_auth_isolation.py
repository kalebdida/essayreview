from .conftest import make_user


def test_register_validation(client):
    assert client.post("/api/auth/register", json={"email": "bad", "password": "password1234"}).status_code == 422
    assert client.post("/api/auth/register", json={"email": "x@y.io", "password": "short"}).status_code == 422
    assert client.post("/api/auth/register", json={"email": "x@y.io", "password": "onlyletterslong"}).status_code == 422


def test_login_and_me(client):
    client.post("/api/auth/register", json={"email": "login@example.com", "password": "password1234"})
    assert client.post("/api/auth/login", json={"email": "login@example.com", "password": "wrongpass123"}).status_code == 401
    r = client.post("/api/auth/login", json={"email": "LOGIN@example.com", "password": "password1234"})
    assert r.status_code == 200
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {r.json()['token']}"})
    assert me.json()["email"] == "login@example.com" and me.json()["usage"]["limit"] > 0
    client.cookies.clear()
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_user_cannot_access_other_users_data(client):
    a, b = make_user(client), make_user(client)
    e = client.post("/api/essays", json={"title": "Private", "content_html": "<p>My secret essay text here.</p>"}, headers=a).json()
    p = client.post("/api/projects", json={"name": "Mine"}, headers=a).json()
    for method, url in [("get", f"/api/essays/{e['id']}"), ("patch", f"/api/essays/{e['id']}"), ("delete", f"/api/essays/{e['id']}"),
                        ("get", f"/api/essays/{e['id']}/versions"), ("get", f"/api/essays/{e['id']}/export"), ("post", f"/api/essays/{e['id']}/reviews"),
                        ("get", f"/api/projects/{p['id']}"), ("post", f"/api/projects/{p['id']}/map")]:
        kw = {"json": {}} if method in ("patch", "post") else {}
        r = getattr(client, method)(url, headers=b, **kw)
        assert r.status_code == 404, (method, url, r.status_code)
    assert all(x["id"] != e["id"] for x in client.get("/api/essays", headers=b).json())
    # cannot attach own essay to someone else's project
    eb = client.post("/api/essays", json={"title": "B"}, headers=b).json()
    assert client.patch(f"/api/essays/{eb['id']}", json={"project_id": p["id"]}, headers=b).status_code == 404


def test_admin_routes_protected(client, user_h, admin_h):
    for url in ["/api/admin/overview", "/api/admin/users", "/api/knowledge/sources", "/api/admin/models", "/api/admin/flags", "/api/admin/errors", "/api/admin/dataset"]:
        assert client.get(url, headers=user_h).status_code == 403, url
        assert client.get(url).status_code == 401, url
        assert client.get(url, headers=admin_h).status_code == 200, url


def test_invite_codes(client, admin_h):
    client.put("/api/admin/settings", json={"require_invite": True}, headers=admin_h)
    try:
        assert client.post("/api/auth/register", json={"email": "inv@example.com", "password": "password1234"}).status_code == 403
        code = client.post("/api/admin/invites", json={"uses": 1}, headers=admin_h).json()["code"]
        assert client.post("/api/auth/register", json={"email": "inv@example.com", "password": "password1234", "invite_code": code}).status_code == 200
        assert client.post("/api/auth/register", json={"email": "inv2@example.com", "password": "password1234", "invite_code": code}).status_code == 403
    finally:
        client.put("/api/admin/settings", json={"require_invite": False}, headers=admin_h)


def test_export_and_delete_account(client):
    h = make_user(client)
    client.post("/api/essays", json={"title": "Exp", "content_html": "<p>Export me please now.</p>"}, headers=h)
    data = client.get("/api/me/export", headers=h).json()
    assert data["essays"][0]["content_text"] == "Export me please now."
    assert client.post("/api/me/delete-account", json={"password": "nope"}, headers=h).status_code == 400
    assert client.post("/api/me/delete-account", json={"password": "password1234"}, headers=h).status_code == 200
    assert client.get("/api/auth/me", headers=h).status_code == 401


def test_on_a_public_address_only_the_owner_can_be_first(client, monkeypatch):
    import pytest
    from fastapi import HTTPException, Response

    from app.config import get_settings
    from app.db import SessionLocal
    from app.models import User
    from app.routers.auth import RegisterIn, register
    db = SessionLocal()
    admins = [u.id for u in db.query(User).filter(User.role == "admin")]
    db.query(User).filter(User.role == "admin").update({"role": "student"})
    db.commit()
    made = None
    try:
        # a public server whose owner forgot to choose a code: nobody gets in, rather than the first stranger becoming the owner
        monkeypatch.setattr(get_settings(), "env", "production")
        assert client.get("/api/auth/config").json()["waiting_for_owner"]
        for code in (None, ""):
            with pytest.raises(HTTPException) as no:  # called directly: outside tests the request limit would answer first
                register(RegisterIn(email="stranger@example.com", password="password1234", name="S", setup_code=code), Response(), db)
            assert no.value.status_code == 403
        monkeypatch.setattr(get_settings(), "env", "test")
        monkeypatch.setattr(get_settings(), "setup_code", "right-code")
        assert client.get("/api/auth/config").json()["waiting_for_owner"]
        who = {"email": "owner-setup@example.com", "password": "password1234", "name": "O"}
        for code in (None, "", "wrong", "ünï"):
            assert client.post("/api/auth/register", json=who | {"setup_code": code}).status_code == 403
        r = client.post("/api/auth/register", json=who | {"setup_code": "right-code"})
        client.cookies.clear()
        made = r.json()["user"]["id"]
        assert r.json()["user"]["role"] == "admin"
        # from now on the code does nothing: others join as students, with or without it
        r = client.post("/api/auth/register", json=who | {"email": "later@example.com", "setup_code": "right-code"})
        client.cookies.clear()
        assert r.status_code == 200 and r.json()["user"]["role"] == "student"
    finally:
        db.query(User).filter(User.id.in_(admins)).update({"role": "admin"})
        if made:
            db.query(User).filter(User.id == made).update({"role": "student"})
        db.commit()
        db.close()


def test_passwords_made_with_the_old_settings_still_work():
    from argon2 import PasswordHasher

    from app.security import hash_password, verify_password
    old = PasswordHasher(memory_cost=65536, time_cost=3, parallelism=4).hash("password1234")
    assert verify_password("password1234", old) and not verify_password("password12345", old)
    new = hash_password("password1234")
    assert "m=19456" in new and verify_password("password1234", new)
