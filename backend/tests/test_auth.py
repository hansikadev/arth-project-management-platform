from app.core.security import create_access_token
from tests.conftest import PASSWORD


def register(client, **overrides):
    body = {"name": "Grace Hopper", "email": "grace@example.com", "password": "Cobol1959", **overrides}
    return client.post("/api/auth/register", json=body)


def test_register_success_hides_password(client):
    r = register(client)
    assert r.status_code == 201
    body = r.json()
    assert body["success"] is True
    assert body["data"]["email"] == "grace@example.com"
    assert "password" not in r.text and "password_hash" not in r.text


def test_register_normalises_email_case(client):
    assert register(client, email="Grace@Example.COM").json()["data"]["email"] == "grace@example.com"


def test_register_duplicate_email(client):
    register(client)
    r = register(client, email="GRACE@example.com")
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "email_taken"


def test_register_invalid_email(client):
    r = register(client, email="not-an-email")
    assert r.status_code == 422
    assert r.json()["success"] is False


def test_register_missing_fields(client):
    r = client.post("/api/auth/register", json={"email": "a@b.com"})
    assert r.status_code == 422
    fields = {d["field"] for d in r.json()["error"]["details"]}
    assert {"name", "password"} <= fields


def test_register_weak_password(client):
    assert register(client, password="short1").status_code == 422
    assert register(client, password="lettersonly").status_code == 422


def test_password_is_hashed(client):
    from sqlalchemy import select

    from app.database.connection import SessionLocal
    from app.models import User

    register(client)
    with SessionLocal() as db:
        stored = db.scalar(select(User.password_hash).where(User.email == "grace@example.com"))
    assert stored != "Cobol1959" and stored.startswith("$2b$")


def test_login_success_returns_token(client):
    register(client)
    r = client.post("/api/auth/login", json={"email": "grace@example.com", "password": "Cobol1959"})
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["token_type"] == "bearer" and data["access_token"]
    assert data["user"]["email"] == "grace@example.com"


def test_login_wrong_password(client):
    register(client)
    r = client.post("/api/auth/login", json={"email": "grace@example.com", "password": "wrong-password1"})
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "invalid_credentials"


def test_login_unknown_email(client):
    r = client.post("/api/auth/login", json={"email": "nobody@example.com", "password": PASSWORD})
    assert r.status_code == 401


def test_missing_token_is_rejected(client):
    for url in ("/api/projects", "/api/tasks", "/api/dashboard/stats", "/api/auth/me"):
        r = client.get(url)
        assert r.status_code == 401, url
        assert r.json()["success"] is False


def test_invalid_token_is_rejected(client):
    r = client.get("/api/auth/me", headers={"Authorization": "Bearer not.a.jwt"})
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "token_invalid"


def test_tampered_token_is_rejected(make_actor, client):
    actor = make_actor()
    tampered = actor.token[:-4] + ("AAAA" if not actor.token.endswith("AAAA") else "BBBB")
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {tampered}"}).status_code == 401


def test_expired_token_is_rejected(make_actor, client):
    actor = make_actor()
    token, _ = create_access_token(actor.id, expires_minutes=-1)
    r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "token_expired"


def test_me_returns_current_user(make_actor):
    actor = make_actor("Linus")
    r = actor.get("/api/auth/me")
    assert r.status_code == 200 and r.json()["data"]["id"] == actor.id


def test_logout_revokes_token(make_actor):
    actor = make_actor()
    assert actor.post("/api/auth/logout").status_code == 200
    r = actor.get("/api/auth/me")
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "token_revoked"
