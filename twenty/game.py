import threading
import uuid

from langgraph.checkpoint.memory import InMemorySaver

from twenty import rules
from twenty.graph import build_graph


class Busy(Exception):
    """A move for this game is already running (e.g. the player double-clicked)."""


class Store:
    """Runs games through the LangGraph graph. Game state lives in memory; the API keeps a copy in the
    database and calls `restore` after a restart so an unfinished game can be resumed."""

    def __init__(self):
        self.graph = build_graph(InMemorySaver())
        self.secrets: dict[str, str] = {}
        self.locks: dict[str, threading.Lock] = {}
        self.latest_id: str | None = None
        self._guard = threading.Lock()

    def _config(self, game_id: str):
        return {"configurable": {"thread_id": game_id}}

    def create(self, secret_id: str | None = None):
        game_id = uuid.uuid4().hex
        with self._guard:
            self.secrets[game_id] = secret_id or rules.pick_secret()
            self.locks[game_id] = threading.Lock()
            self.latest_id = game_id
        return game_id

    def knows(self, game_id: str) -> bool:
        return game_id in self.secrets

    def restore(self, game_id: str, secret_id: str, history: list, used: int, hinted: bool, status: str):
        """Rebuild a game the process no longer has in memory (e.g. after the game was restarted)."""
        with self._guard:
            if game_id in self.secrets:
                return
            self.secrets[game_id] = secret_id
            self.locks[game_id] = threading.Lock()
        self.graph.update_state(self._config(game_id), {
            "secret_id": secret_id, "history": list(history), "used": used, "hinted": hinted, "status": status,
        }, as_node="answer_question")

    def state(self, game_id: str):
        return self.graph.get_state(self._config(game_id)).values

    def check(self, game_id: str, turn: dict):
        values = self.state(game_id)
        if values.get("status") in ("won", "lost"):
            raise rules.BadMove("Game Over. Start a new one.")
        if turn["action"] == "hint":
            if values.get("hinted"):
                raise rules.BadMove("You have already used your hint.")
            if values.get("used", 0) < rules.HINT_AFTER:
                raise rules.BadMove(f"A hint unlocks after {rules.HINT_AFTER} questions.")

    def play(self, game_id: str, turn: dict):
        lock = self.locks[game_id]
        if not lock.acquire(blocking=False):     # one move at a time per game
            raise Busy("The host is still answering your last move.")
        try:
            self.check(game_id, turn)
            self.graph.invoke({"turn": turn, "secret_id": self.secrets[game_id]}, self._config(game_id))
            return self.view(game_id)
        finally:
            lock.release()

    def view(self, game_id: str):
        values = self.state(game_id)
        secret = rules.BY_ID[self.secrets[game_id]]
        status = values.get("status", "playing")
        used = values.get("used", 0)
        return {"id": game_id, "category": secret["category"], "history": values.get("history", []),
                "used": used, "max": rules.MAX_QUESTIONS, "status": status,
                "hint_ready": status == "playing" and used >= rules.HINT_AFTER and not values.get("hinted"),
                "answer": secret["name"] if status != "playing" else None}   # the secret never leaves while playing
