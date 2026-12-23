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
    # On SQLite the next account can get the same number: the old session must not open it.
    make_user(client)
    assert client.get("/api/auth/me", headers=h).status_code == 401


def test_the_export_has_everything_about_a_student_and_nothing_else(client):
    from app.db import Base, SessionLocal
    from app.models import AcademyModule, AcademyProgress, EssayVersion, Review, ReviewFeedback, SavedResource, Suggestion
    personal = {t.name for t in Base.metadata.sorted_tables for fk in t.foreign_keys if fk.column.table.name in ("users", "essays", "reviews")}
    assert personal == {"projects", "essays", "essay_versions", "reviews", "suggestions", "review_feedback", "saved_resources", "academy_progress", "usage_events",
                        "writing_profiles", "guides"} | {"annotations", "knowledge_sources"}  # a new table goes into the export as well, unless it is an administrator's work on the library
    h = make_user(client)
    uid = client.get("/api/auth/me", headers=h).json()["id"]
    e = client.post("/api/essays", json={"title": "Rice", "content_html": "<p>My grandmother measures rice.</p>", "deadline": "2027-01-01"}, headers=h).json()
    client.post("/api/projects", json={"name": "Fall"}, headers=h)
    g = client.post("/api/guides", json={"kind": "personal_statement"}, headers=h).json()
    client.patch(f"/api/guides/{g['id']}", json={"put": [{"key": "answers", "id": g["plan"]["collect"][0]["id"], "value": "I weigh rice by hand."}]}, headers=h)
    client.post("/api/essays", json={"title": "Other", "content_html": "<p>Somebody else's words.</p>"}, headers=make_user(client))
    with SessionLocal() as db:
        v = db.query(EssayVersion).filter_by(essay_id=e["id"]).first()
        r = Review(essay_id=e["id"], user_id=uid, version_id=v.id if v else None, mode="comprehensive", status="completed", result={"verdict": "Clear."},
                   sources=[{"title": "A book", "excerpt": "words the owner may not pass on", "excerpt_visible": False}])
        db.add(r)
        db.flush()
        db.add_all([Suggestion(review_id=r.id, essay_id=e["id"], original="measures", suggested="counts", reason="x", status="edited", final_text="weighs"),
                    ReviewFeedback(review_id=r.id, user_id=uid, rating=4, comment="Helpful."), SavedResource(user_id=uid, kind="principle", ref_id="1"),
                    AcademyProgress(user_id=uid, module_id=db.query(AcademyModule.id).first()[0], completed=True, practice="The scale was never used.")])
        db.commit()
    got = client.get("/api/me/export", headers=h)
    d, text = got.json(), got.text
    assert d["essays"][0]["deadline"] == "2027-01-01" and d["essays"][0]["reviews"][0]["suggestions"][0]["final_text"] == "weighs"
    assert d["ratings"][0]["comment"] == "Helpful." and d["saved"][0]["kind"] == "principle" and d["academy"][0]["completed"]
    assert list(d["guides"][0]["data"]["answers"].values()) == ["I weigh rice by hand."] and d["academy"][0]["practice"] == "The scale was never used."
    assert d["projects"][0]["name"] == "Fall" and [a["kind"] for a in d["activity"]] == ["register"] and d["user"]["name"] is not None
    assert "A book" in text and not any(x in text for x in ("may not pass on", "password_hash", "argon2", "Somebody else"))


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


def _in(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_a_new_password_signs_out_every_other_device(client):
    signup = client.post("/api/auth/register", json={"email": "devices@example.com", "password": "password1234"}).json()
    phone, laptop = _in(signup["token"]), _in(client.post("/api/auth/login", json={"email": "devices@example.com", "password": "password1234"}).json()["token"])
    client.cookies.clear()
    assert client.get("/api/reviews/999999/live", headers=phone).json() == {"status": "over"}  # the one address that doesn't ask the database each time
    assert client.post("/api/auth/password", json={"current_password": "password1234", "new_password": "onlyletterslong"}, headers=laptop).status_code == 422
    assert client.get("/api/auth/me", headers=phone).status_code == 200
    r = client.post("/api/auth/password", json={"current_password": "password1234", "new_password": "different5678"}, headers=laptop)
    assert client.get("/api/auth/me").status_code == 200  # this device got a new cookie with the answer
    client.cookies.clear()
    assert client.get("/api/auth/me", headers=_in(r.json()["token"])).status_code == 200
    for old in (phone, laptop):
        assert client.get("/api/auth/me", headers=old).status_code == client.get("/api/reviews/999999/live", headers=old).status_code == 401
        assert "sign in again" in client.get("/api/auth/me", headers=old).json()["detail"]


def test_a_forgotten_password_is_replaced_through_a_link_from_the_owner(client, admin_h, user_h, monkeypatch):
    u = client.post("/api/auth/register", json={"email": "forgot@example.com", "password": "password1234", "name": "F"}).json()
    client.cookies.clear()
    uid, old = u["user"]["id"], _in(u["token"])
    ask = f"/api/admin/users/{uid}/password-link"
    assert [client.post(ask, headers=h).status_code for h in (user_h, old, {})] == [403, 403, 401]
    assert client.post("/api/admin/users/999999/password-link", headers=admin_h).status_code == 404
    link, second = (client.post(ask, headers=admin_h).json() for _ in range(2))
    page, key = link["path"].split("#")
    assert page == "/new-password" and link["hours"] == 24

    def use(key: str, password: str = "remembered9876"):
        r = client.post("/api/auth/new-password", json={"key": key, "new_password": password})
        client.cookies.clear()
        return r
    # The link isn't a login, a login isn't a link, and neither works after a change to it.
    assert client.get("/api/auth/me", headers=_in(key)).status_code == 401
    assert [use(k).status_code for k in (u["token"], key[:-3] + "abc", "")] == [410, 410, 410]
    assert use(key, "short1").status_code == use(key, "onlyletterslong").status_code == 422  # and a refused password doesn't use it up
    assert client.get("/api/auth/me", headers=old).status_code == 200
    r = use(key)
    assert r.status_code == 200 and client.get("/api/auth/me", headers=_in(r.json()["token"])).json()["email"] == "forgot@example.com"
    assert client.get("/api/auth/me", headers=old).status_code == 401
    assert [client.post("/api/auth/login", json={"email": "forgot@example.com", "password": p}).status_code for p in ("password1234", "remembered9876")] == [401, 200]
    client.cookies.clear()
    assert [use(k["path"].split("#")[1]).status_code for k in (link, second)] == [410, 410]  # once, and the other one is void with it
    # Too old, or for an account that is switched off.
    monkeypatch.setattr("app.security.LINK_HOURS", -1)
    assert use(client.post(ask, headers=admin_h).json()["path"].split("#")[1]).status_code == 410
    monkeypatch.undo()
    fresh = client.post(ask, headers=admin_h).json()["path"].split("#")[1]
    client.patch(f"/api/admin/users/{uid}", json={"is_active": False}, headers=admin_h)
    assert use(fresh).status_code == 410 and client.post(ask, headers=admin_h).status_code == 409


def test_an_owner_who_is_locked_out_gets_back_in_through_the_settings_of_the_server(client, admin_h, monkeypatch):
    from app.config import get_settings
    from app.db import SessionLocal
    from app.seed.bootstrap import bootstrap
    owner = client.get("/api/auth/me", headers=admin_h).json()
    monkeypatch.setattr(get_settings(), "bootstrap_admin_email", "Second-Key@example.com")
    monkeypatch.setattr(get_settings(), "bootstrap_admin_password", "from-the-settings-1")
    for _ in range(2):  # a restart with the same settings changes nothing
        with SessionLocal() as db:
            bootstrap(db)
    helper = _in(client.post("/api/auth/login", json={"email": "second-key@example.com", "password": "from-the-settings-1"}).json()["token"])
    client.cookies.clear()
    link = client.post(f"/api/admin/users/{owner['id']}/password-link", headers=helper).json()
    assert link["path"].startswith("/new-password#") and client.get("/api/auth/me", headers=admin_h).status_code == 200


def test_passwords_made_with_the_old_settings_still_work():
    from argon2 import PasswordHasher

    from app.security import hash_password, verify_password
    old = PasswordHasher(memory_cost=65536, time_cost=3, parallelism=4).hash("password1234")
    assert verify_password("password1234", old) and not verify_password("password12345", old)
    new = hash_password("password1234")
    assert "m=19456" in new and verify_password("password1234", new)
