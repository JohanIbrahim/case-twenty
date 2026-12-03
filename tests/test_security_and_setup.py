from fastapi.testclient import TestClient

from tests.conftest import LOCAL
from twenty import api, llm, settings


def test_requests_for_other_hosts_are_refused(client):
    assert client.get("/api/health", headers={"host": "evil.example.com"}).status_code == 400
    assert client.get("/api/health").status_code == 200


def test_no_api_docs_or_unknown_api_paths(client):
    for path in ("/api/docs", "/api/openapi.json", "/api/redoc", "/api/nope"):
        assert client.get(path).status_code == 404, path


def test_writes_from_another_website_are_refused(client):
    r = client.post("/api/auth/login", json={"email": "a@b.co", "password": "x"},
                    headers={"origin": "https://evil.example.com"})
    assert r.status_code == 403
    ok = client.post("/api/auth/login", json={"email": "a@b.co", "password": "x"},
                     headers={"origin": "http://localhost:3010"})
    assert ok.status_code == 401                          # allowed through, just the wrong password


def test_setup_endpoints_are_local_only(fake_model):
    with TestClient(api.app, base_url=LOCAL, client=("192.168.1.50", 50000)) as remote:
        assert remote.get("/api/setup/status").status_code == 403
        assert remote.post("/api/setup/save", json={"key": "sk-" + "x.y" * 10}).status_code == 403


def test_setup_status_never_returns_the_key(client, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY")
    settings.save({"OPENAI_API_KEY": "sk-proj.verysecret.value.9876"})
    status = client.get("/api/setup/status").json()
    assert status["configured"] and status["keyHint"] == "••••9876"
    assert "verysecret" not in str(status)


def test_first_run_needs_a_key_and_skip_email_is_allowed(client, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY")
    assert client.get("/api/setup/public").json() == {"configured": False, "emailEnabled": False}
    assert client.post("/api/setup/save", json={"skip_email": True}).status_code == 400   # key required
    r = client.post("/api/setup/save", json={"key": "sk-proj.fake.key.abcd.1234", "skip_email": True})
    assert r.status_code == 200 and r.json()["configured"] and not r.json()["emailEnabled"]
    assert settings.load_file() == {"OPENAI_API_KEY": "sk-proj.fake.key.abcd.1234"}


def test_test_key_button_reports_the_result(client, monkeypatch):
    monkeypatch.setattr(llm, "test_key", lambda key, model: (key.endswith("good"), "checked"))
    assert client.post("/api/setup/test-key", json={"key": "sk-very-good"}).json()["ok"] is True
    assert client.post("/api/setup/test-key", json={"key": "sk-very-bad"}).json()["ok"] is False
