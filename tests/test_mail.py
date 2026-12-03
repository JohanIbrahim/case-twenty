import re

from tests.conftest import sign_up
from twenty import mailer, settings


def test_mail_server_is_guessed_from_the_address():
    assert mailer.guess("me@gmail.com")["host"] == "smtp.gmail.com"
    assert mailer.guess("me@outlook.com")["provider"] == "Outlook"
    assert mailer.guess("me@yahoo.com")["port"] == 465
    assert mailer.guess("me@my-company.example") is None


def test_forgot_password_is_off_without_email(client, player):
    r = client.post("/api/auth/forgot", json={"email": "ana@example.com"})
    assert r.status_code == 409 and r.json()["code"] == "reset_off"
    assert "Add an email in Settings" in r.json()["detail"]


def test_reset_mail_link_works_and_logs_out_everywhere(client, player, monkeypatch):
    sent = []
    monkeypatch.setattr(mailer, "_deliver", lambda frm, pw, where, msg: sent.append(msg))
    settings.save({"MAIL_FROM": "game@gmail.com", "MAIL_PASSWORD": "app-password"})
    assert client.get("/api/setup/public").json()["emailEnabled"] is True
    r = client.post("/api/auth/forgot", json={"email": "ANA@example.com"}, headers={"origin": "http://127.0.0.1:8401"})
    assert r.status_code == 200 and len(sent) == 1
    assert sent[0]["To"] == "ana@example.com"
    token = re.search(r"reset-password\?token=([\w-]+)", sent[0].get_content()).group(1)
    assert client.post("/api/auth/reset", json={"token": token, "password": "brandnew123"}).status_code == 200
    assert client.get("/api/me").status_code == 401                       # old session ended
    assert client.post("/api/auth/reset", json={"token": token, "password": "again12345"}).status_code == 400
    assert client.post("/api/auth/login", json={"email": "ana@example.com", "password": "brandnew123"}).status_code == 200


def test_unknown_email_gets_the_same_answer(client, monkeypatch):
    sent = []
    monkeypatch.setattr(mailer, "_deliver", lambda *a: sent.append(a))
    settings.save({"MAIL_FROM": "game@gmail.com", "MAIL_PASSWORD": "app-password"})
    r = client.post("/api/auth/forgot", json={"email": "nobody@example.com"})
    assert r.status_code == 200 and sent == []


def test_test_email_explains_app_passwords(client, monkeypatch):
    import smtplib

    def refuse(*_):
        raise smtplib.SMTPAuthenticationError(535, b"bad")
    monkeypatch.setattr(mailer, "_deliver", refuse)
    r = client.post("/api/setup/test-email", json={"mail_from": "me@gmail.com", "mail_password": "normal-password"})
    assert r.json()["ok"] is False and "app password" in r.json()["message"]
