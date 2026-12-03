import pytest

from tests.conftest import sign_up
from twenty import db


def test_sign_up_logs_in_with_an_httponly_cookie(client):
    r = client.post("/api/auth/register", json={"email": "Ana@Example.com", "username": "Ana", "password": "password1"})
    assert r.status_code == 200
    cookie = r.headers["set-cookie"].lower()
    assert "ct_session=" in cookie and "httponly" in cookie and "samesite=lax" in cookie
    user = r.json()["user"]
    assert user["email"] == "ana@example.com" and user["inGameId"].startswith("CT-")
    assert client.get("/api/me").json()["user"]["username"] == "Ana"


def test_email_is_unique_ignoring_case(client):
    sign_up(client, email="ana@example.com", username="Ana")
    r = client.post("/api/auth/register", json={"email": "ANA@EXAMPLE.COM", "username": "Other", "password": "password1"})
    assert r.status_code == 409 and "email" in r.json()["detail"]


def test_username_is_unique_ignoring_case(client):
    sign_up(client, email="a@example.com", username="Detective")
    r = client.post("/api/auth/register", json={"email": "b@example.com", "username": "DETECTIVE", "password": "password1"})
    assert r.status_code == 409 and "username" in r.json()["detail"]


def test_custom_game_id_is_unique_ignoring_case(client):
    assert sign_up(client, email="a@example.com", username="A1", inGameId="sherlock")["inGameId"] == "SHERLOCK"
    r = client.post("/api/auth/register", json={"email": "b@example.com", "username": "B1", "password": "password1",
                                                 "inGameId": "Sherlock"})
    assert r.status_code == 409
    check = client.get("/api/auth/check-id", params={"id": "sherlock"}).json()
    assert check["available"] is False


def test_database_refuses_to_change_a_game_id(client):
    user = sign_up(client)
    with pytest.raises(db.IntegrityError.__mro__[1]):        # IntegrityError / DatabaseError from either engine
        db.run("UPDATE users SET game_id = 'NEW-ID' WHERE id = :id", id=user["id"])
    assert client.get("/api/me").json()["user"]["inGameId"] == user["inGameId"]


def test_database_unique_rules_hold_even_without_the_app_checks(client):
    sign_up(client, email="a@example.com", username="Same")
    with pytest.raises(db.IntegrityError):
        db.run("INSERT INTO users (id, email, username, game_id, password_hash, created_at) "
               "VALUES ('x', 'b@example.com', 'SAME', 'CT-ZZZZZZ', 'h', 'now')")


def test_wrong_password_is_refused(client):
    sign_up(client)
    client.post("/api/auth/logout")
    r = client.post("/api/auth/login", json={"email": "ana@example.com", "password": "nope-nope"})
    assert r.status_code == 401
    assert client.post("/api/auth/login", json={"email": "ANA@example.com", "password": "password1"}).status_code == 200


def test_logout_ends_the_session(client):
    sign_up(client)
    client.post("/api/auth/logout")
    assert client.get("/api/me").status_code == 401


def test_change_password_needs_the_current_one(client):
    sign_up(client)
    bad = client.post("/api/me/password", json={"currentPassword": "wrong-one", "newPassword": "newpassword1"})
    assert bad.status_code == 400
    ok = client.post("/api/me/password", json={"currentPassword": "password1", "newPassword": "newpassword1"})
    assert ok.status_code == 200


def test_change_username_respects_uniqueness(client):
    sign_up(client, email="a@example.com", username="Taken")
    client.post("/api/auth/logout")
    sign_up(client, email="b@example.com", username="Mine")
    assert client.post("/api/me/username", json={"username": "taken"}).status_code == 409
    assert client.post("/api/me/username", json={"username": "Mine Two"}).json()["user"]["username"] == "Mine Two"
