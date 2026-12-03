"""Test fixtures. Tests run against a real PostgreSQL database (TEST_DATABASE_URL)."""
import os

os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://arth:arth_dev_password@localhost:5432/arth_pm_test"
)
os.environ.setdefault("BCRYPT_ROUNDS", "4")  # fast hashing in tests only
os.environ.setdefault("SECRET_KEY", "test-secret-key-not-for-production-0123456789")

import itertools  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

import app.models  # noqa: E402,F401
from app.database.base import Base  # noqa: E402
from app.database.connection import engine  # noqa: E402
from app.main import app  # noqa: E402

PASSWORD = "Password123"
_counter = itertools.count(1)


@pytest.fixture(scope="session", autouse=True)
def schema():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture(autouse=True)
def clean_tables():
    yield
    with engine.begin() as conn:
        tables = ", ".join(t.name for t in Base.metadata.sorted_tables)
        conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


class Actor:
    """A registered, logged-in user with helpers for authenticated requests."""

    def __init__(self, client: TestClient, name: str):
        self.client = client
        self.email = f"{name.lower().replace(' ', '')}{next(_counter)}@example.com"
        r = client.post("/api/auth/register", json={"name": name, "email": self.email, "password": PASSWORD})
        assert r.status_code == 201, r.text
        self.id = r.json()["data"]["id"]
        r = client.post("/api/auth/login", json={"email": self.email, "password": PASSWORD})
        self.token = r.json()["data"]["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}

    def get(self, url, **kw):
        return self.client.get(url, headers=self.headers, **kw)

    def post(self, url, json=None):
        return self.client.post(url, headers=self.headers, json=json)

    def put(self, url, json=None):
        return self.client.put(url, headers=self.headers, json=json)

    def patch(self, url, json=None):
        return self.client.patch(url, headers=self.headers, json=json)

    def delete(self, url):
        return self.client.delete(url, headers=self.headers)

    # convenience builders
    def create_project(self, name="Apollo", description="Moonshot"):
        r = self.post("/api/projects", {"name": name, "description": description})
        assert r.status_code == 201, r.text
        return r.json()["data"]

    def add_member(self, project_id, other: "Actor"):
        r = self.post(f"/api/projects/{project_id}/members", {"email": other.email})
        assert r.status_code == 201, r.text

    def create_task(self, project_id, **fields):
        body = {"title": "Write spec", "description": "Details", "priority": "Medium", **fields}
        r = self.post(f"/api/projects/{project_id}/tasks", body)
        assert r.status_code == 201, r.text
        return r.json()["data"]


@pytest.fixture
def make_actor(client):
    return lambda name="User": Actor(client, name)


@pytest.fixture
def team(make_actor):
    """owner + member + outsider, with a project owned by `owner` that `member` belongs to."""
    owner, member, outsider = make_actor("Owner"), make_actor("Member"), make_actor("Outsider")
    project = owner.create_project()
    owner.add_member(project["id"], member)
    return {"owner": owner, "member": member, "outsider": outsider, "project": project}
