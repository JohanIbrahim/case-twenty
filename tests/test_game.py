import pytest

from twenty import rules
from twenty.game import Busy, Store
from twenty.llm import BadReply


def ask(store, gid, text="Is it alive?"):
    return store.play(gid, {"action": "ask", "text": text})


def test_question_costs_one_move_and_is_logged(fake_model):
    store = Store()
    gid = store.create("cat")
    view = ask(store, gid)
    assert view["used"] == 1
    assert view["history"] == [{"who": "you", "text": "Is it alive?"}, {"who": "host", "text": "yes"}]


def test_secret_is_hidden_until_the_game_ends(fake_model):
    store = Store()
    gid = store.create("cat")
    assert ask(store, gid)["answer"] is None
    view = store.play(gid, {"action": "guess", "text": "cat"})
    assert view["status"] == "won" and view["answer"] == "cat"


def test_wrong_guess_costs_a_move(fake_model):
    store = Store()
    gid = store.create("cat")
    view = store.play(gid, {"action": "guess", "text": "dog"})
    assert view["status"] == "playing" and view["used"] == 1
    assert fake_model.calls == 0                  # guesses are checked by the rules, not the model


def test_hint_is_locked_before_ten_moves_and_works_once(fake_model):
    store = Store()
    gid = store.create("cat")
    with pytest.raises(rules.BadMove, match="unlocks after 10"):
        store.play(gid, {"action": "hint"})
    for _ in range(rules.HINT_AFTER):
        ask(store, gid)
    assert store.view(gid)["hint_ready"]
    view = store.play(gid, {"action": "hint"})
    assert view["history"][-1]["text"].startswith("Hint:") and view["used"] == 11
    with pytest.raises(rules.BadMove, match="already used"):
        store.play(gid, {"action": "hint"})


def test_hint_never_names_the_secret(fake_model):
    fake_model.hint = "It is a cat."
    store = Store()
    gid = store.create("cat")
    for _ in range(rules.HINT_AFTER):
        ask(store, gid)
    hint = store.play(gid, {"action": "hint"})["history"][-1]["text"]
    assert "cat" not in hint.lower().replace("hint:", "")


def test_twenty_moves_end_the_game_and_reveal_the_secret(fake_model):
    store = Store()
    gid = store.create("dog")
    for _ in range(rules.MAX_QUESTIONS):
        view = ask(store, gid)
    assert view["status"] == "lost" and view["used"] == 20
    assert view["history"][-1]["text"] == "Out of questions. It was dog"
    with pytest.raises(rules.BadMove, match="Game Over"):
        ask(store, gid)


def test_unreadable_model_reply_becomes_unclear(fake_model):
    fake_model.error = BadReply("nonsense")
    store = Store()
    gid = store.create("cat")
    assert ask(store, gid)["history"][-1] == {"who": "host", "text": "unclear"}


def test_one_move_at_a_time(fake_model):
    store = Store()
    gid = store.create("cat")
    store.locks[gid].acquire()
    with pytest.raises(Busy):
        ask(store, gid)


def test_restore_continues_a_saved_game(fake_model):
    first = Store()
    gid = first.create("cat")
    for _ in range(3):
        view = ask(first, gid)
    second = Store()                               # e.g. the game was restarted
    second.restore(gid, "cat", view["history"], view["used"], False, "playing")
    assert second.view(gid)["used"] == 3
    assert ask(second, gid)["used"] == 4
