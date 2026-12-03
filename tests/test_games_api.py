from tests.conftest import sign_up
from twenty import api, rules
from twenty.game import Store
from twenty.llm import KeyProblem


def new_game(client):
    r = client.post("/api/games")
    assert r.status_code == 200
    return r.json()


def test_full_game_win_is_recorded_once_with_points(client, player):
    game = new_game(client)
    assert game["answer"] is None
    client.post(f"/api/games/{game['id']}/ask", json={"text": "Is it alive?"})
    secret = api.store.secrets[game["id"]]
    won = client.post(f"/api/games/{game['id']}/guess", json={"text": rules.BY_ID[secret]["name"]}).json()
    assert won["status"] == "won" and won["used"] == 2
    again = client.post(f"/api/games/{game['id']}/ask", json={"text": "Still there?"})
    assert again.status_code == 409                      # game over: nothing changes any more
    me = client.get("/api/me").json()
    assert me["stats"]["wins"] == 1 and me["stats"]["played"] == 1
    assert me["recent"][0]["points"]["total"] == (20 - 2 + 1) * 10
    board = client.get("/api/leaderboard").json()["rows"]
    assert board[0]["username"] == "Ana" and board[0]["bestScore"] == 2


def test_losing_after_twenty_moves(client, player):
    game = new_game(client)
    for _ in range(rules.MAX_QUESTIONS):
        view = client.post(f"/api/games/{game['id']}/ask", json={"text": "Is it big?"}).json()
    assert view["status"] == "lost" and view["answer"]
    assert client.get("/api/me").json()["stats"]["losses"] == 1


def test_players_cannot_see_each_others_games(client):
    sign_up(client, email="a@example.com", username="A1")
    game = new_game(client)
    client.post("/api/auth/logout")
    sign_up(client, email="b@example.com", username="B1")
    assert client.get(f"/api/games/{game['id']}").status_code == 404
    assert client.post(f"/api/games/{game['id']}/ask", json={"text": "Is it alive?"}).status_code == 404


def test_unfinished_game_resumes_after_a_restart(client, player, monkeypatch):
    game = new_game(client)
    client.post(f"/api/games/{game['id']}/ask", json={"text": "Is it alive?"})
    monkeypatch.setattr(api, "store", Store())             # the game was closed and opened again
    latest = client.get("/api/games/latest").json()
    assert latest["id"] == game["id"] and latest["used"] == 1 and len(latest["history"]) == 2
    assert client.post(f"/api/games/{game['id']}/ask", json={"text": "Is it big?"}).json()["used"] == 2


def test_questions_must_be_2_to_200_characters(client, player):
    game = new_game(client)
    for text in ("a", "x" * 201):
        r = client.post(f"/api/games/{game['id']}/ask", json={"text": text})
        assert r.status_code == 409 and "between 2 and 200" in r.json()["detail"]


def test_second_move_while_one_is_running_gets_409(client, player):
    game = new_game(client)
    api.store.locks[game["id"]].acquire()
    r = client.post(f"/api/games/{game['id']}/ask", json={"text": "Is it alive?"})
    assert r.status_code == 409 and r.json()["code"] == "busy"


def test_rejected_key_gives_a_clear_message_not_a_crash(client, player, fake_model):
    fake_model.error = KeyProblem("OpenAI rejected your API key.")
    game = new_game(client)
    r = client.post(f"/api/games/{game['id']}/ask", json={"text": "Is it alive?"})
    assert r.status_code == 503 and r.json()["code"] == "key_rejected"
    fake_model.error = None
    assert client.post(f"/api/games/{game['id']}/ask", json={"text": "Is it alive?"}).json()["used"] == 1


def test_games_need_a_login(client):
    assert client.post("/api/games").status_code == 401
    assert client.get("/api/leaderboard").status_code == 401
