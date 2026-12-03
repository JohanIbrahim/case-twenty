"""Shared test setup.

* Every test gets its own empty data folder and SQLite database (set TEST_DATABASE_URL to run on Postgres).
* The model is a stand-in (`fake_model`): no OpenAI calls, no cost.
* Settings from a developer's own .env are hidden from the tests.
"""
import pytest
from fastapi.testclient import TestClient

from twenty import api, db, settings
from twenty.game import Store
from twenty.models import Hint, Reply

LOCAL = "http://127.0.0.1:8401"


class FakeModel:
    """Answers every question with `answer` (or raises `error`). Counts calls."""

    def __init__(self):
        self.answer = "yes"
        self.hint = "It is often found close to people."
        self.error: Exception | None = None
        self.calls = 0

    def __call__(self, system, user, shape, tries=2):
        self.calls += 1
        if self.error:
            raise self.error
        return Reply(answer=self.answer) if shape is Reply else Hint(hint=self.hint)


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    import os
    for name in settings.KEYS + ("MAIL_SECURITY",):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("TWENTY_DATA_DIR", str(tmp_path / "data"))
    test_db = os.environ.get("TEST_DATABASE_URL")
    if test_db:
        monkeypatch.setenv("DATABASE_URL", test_db)
    db.reset_engine()
    if test_db:
        db.run("TRUNCATE users, sessions, games, reset_tokens CASCADE")
    yield
    db.reset_engine()


@pytest.fixture
def fake_model(monkeypatch):
    fake = FakeModel()
    monkeypatch.setattr("twenty.graph.ask_json", fake)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test.key.for.tests.only")
    return fake


@pytest.fixture
def client(fake_model, monkeypatch):
    monkeypatch.setattr(api, "store", Store())
    with TestClient(api.app, base_url=LOCAL, client=("127.0.0.1", 50000)) as c:
        yield c


def sign_up(c, email="ana@example.com", username="Ana", password="password1", **extra):
    r = c.post("/api/auth/register", json={"email": email, "username": username, "password": password, **extra})
    assert r.status_code == 200, r.text
    return r.json()["user"]


@pytest.fixture
def player(client):
    return sign_up(client)
