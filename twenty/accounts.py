"""Accounts, sessions, password reset, saved games, stats and the leaderboard."""
import base64
import hashlib
import hmac
import json
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from twenty import db, mailer, rules

SESSION_DAYS = 30
RESET_MINUTES = 30
GAME_ID_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"   # no 0/O/1/I, easy to read out loud
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
GAME_ID_RE = re.compile(r"^[A-Z0-9_-]{3,16}$")
RANK_TITLES = [(5000, "Mastermind"), (2500, "Detective"), (1000, "Inspector"), (300, "Sleuth"), (0, "Rookie")]


class Problem(Exception):
    """A user-facing problem (bad input, duplicate, wrong password...). `status` is the HTTP status."""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


class ResetOff(Problem):
    def __init__(self):
        super().__init__("Password reset is off. Add an email in Settings.", 409)


# ── passwords & tokens ──────────────────────────────────────────────────────

def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return "scrypt$16384$8$1$" + base64.b64encode(salt).decode() + "$" + base64.b64encode(digest).decode()


def verify_password(stored: str, password: str) -> bool:
    try:
        _, n, r, p, salt, digest = stored.split("$")
        check = hashlib.scrypt(password.encode(), salt=base64.b64decode(salt), n=int(n), r=int(r), p=int(p),
                               dklen=len(base64.b64decode(digest)))
        return hmac.compare_digest(check, base64.b64decode(digest))
    except (ValueError, TypeError):
        return False


def sha256(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def _later(**delta) -> str:
    return (datetime.now(timezone.utc) + timedelta(**delta)).isoformat(timespec="seconds")


def _public(user: dict) -> dict:
    return {"id": user["id"], "email": user["email"], "username": user["username"], "inGameId": user["game_id"]}


# ── validation ──────────────────────────────────────────────────────────────

def clean_email(email: str) -> str:
    email = (email or "").strip().lower()
    if not EMAIL_RE.match(email) or len(email) > 254:
        raise Problem("Enter a valid email address.")
    return email


def clean_username(name: str) -> str:
    name = " ".join((name or "").split())
    if not 2 <= len(name) <= 24:
        raise Problem("Username must be 2–24 characters.")
    return name


def check_password(password: str) -> str:
    if not 8 <= len(password or "") <= 128:
        raise Problem("Password must be at least 8 characters.")
    return password


def clean_game_id(game_id: str) -> str:
    game_id = (game_id or "").strip().upper().lstrip("#")
    if not GAME_ID_RE.match(game_id):
        raise Problem("Game ID must be 3–16 letters, numbers, - or _.")
    return game_id


# ── users ───────────────────────────────────────────────────────────────────

def find_user(field: str, value: str) -> dict | None:
    assert field in ("id", "email", "username", "game_id")
    if field == "id":
        return db.one("SELECT * FROM users WHERE id = :v", v=value)
    return db.one(f"SELECT * FROM users WHERE lower({field}) = lower(:v)", v=value)


def random_game_id() -> str:
    for _ in range(20):
        candidate = "CT-" + "".join(secrets.choice(GAME_ID_ALPHABET) for _ in range(6))
        if not find_user("game_id", candidate):
            return candidate
    raise Problem("Could not pick a free Game ID, try again.", 500)


def game_id_available(game_id: str) -> dict:
    try:
        cleaned = clean_game_id(game_id)
    except Problem as error:
        return {"available": False, "id": (game_id or "").upper(), "reason": str(error)}
    taken = find_user("game_id", cleaned)
    return {"available": not taken, "id": cleaned, "reason": "Already taken." if taken else None}


def register(email: str, username: str, password: str, game_id: str | None = None) -> dict:
    email, username, password = clean_email(email), clean_username(username), check_password(password)
    game_id = clean_game_id(game_id) if game_id else random_game_id()
    if find_user("email", email):
        raise Problem("An account with this email already exists.", 409)
    if find_user("username", username):
        raise Problem(f"The username {username} is already taken.", 409)
    if find_user("game_id", game_id):
        raise Problem(f"Game ID {game_id} is already taken.", 409)
    user_id = uuid.uuid4().hex
    try:
        db.run("INSERT INTO users (id, email, username, game_id, password_hash, created_at) "
               "VALUES (:id, :email, :username, :game_id, :hash, :now)",
               id=user_id, email=email, username=username, game_id=game_id, hash=hash_password(password), now=db.now())
    except db.IntegrityError as error:          # two sign-ups racing for the same name: the database decides
        detail = str(error.orig).lower()
        what = "Game ID" if "game_id" in detail else "username" if "username" in detail else "email"
        raise Problem(f"That {what} was just taken, try another.", 409) from None
    return _public(find_user("id", user_id))


def login(email: str, password: str) -> dict:
    user = find_user("email", (email or "").strip())
    if not user or not verify_password(user["password_hash"], password or ""):
        raise Problem("Wrong email or password.", 401)
    return _public(user)


def new_session(user_id: str) -> str:
    token = secrets.token_urlsafe(32)
    db.run("INSERT INTO sessions (token_hash, user_id, created_at, expires_at) VALUES (:t, :u, :now, :exp)",
           t=sha256(token), u=user_id, now=db.now(), exp=_later(days=SESSION_DAYS))
    return token


def user_for_session(token: str | None) -> dict | None:
    if not token:
        return None
    row = db.one("SELECT u.* FROM sessions s JOIN users u ON u.id = s.user_id "
                 "WHERE s.token_hash = :t AND s.expires_at > :now", t=sha256(token), now=db.now())
    return _public(row) if row else None


def end_session(token: str | None) -> None:
    if token:
        db.run("DELETE FROM sessions WHERE token_hash = :t", t=sha256(token))


def change_username(user_id: str, username: str) -> dict:
    username = clean_username(username)
    other = find_user("username", username)
    if other and other["id"] != user_id:
        raise Problem(f"The username {username} is already taken.", 409)
    try:
        db.run("UPDATE users SET username = :n WHERE id = :id", n=username, id=user_id)
    except db.IntegrityError:
        raise Problem(f"The username {username} is already taken.", 409) from None
    return _public(find_user("id", user_id))


def change_password(user_id: str, current: str, new: str) -> None:
    user = find_user("id", user_id)
    if not user or not verify_password(user["password_hash"], current or ""):
        raise Problem("Your current password is incorrect.")
    if current == new:
        raise Problem("Pick a password different from the current one.")
    db.run("UPDATE users SET password_hash = :h WHERE id = :id", h=hash_password(check_password(new)), id=user_id)


# ── password reset (only when the player added an email in Settings) ────────

def forgot_password(email: str, page_url: str) -> None:
    if not mailer.enabled():
        raise ResetOff()
    user = find_user("email", (email or "").strip())
    if not user:
        return                                    # same answer either way: don't reveal who has an account
    token = secrets.token_urlsafe(32)
    db.run_many([
        ("DELETE FROM reset_tokens WHERE user_id = :u", {"u": user["id"]}),
        ("INSERT INTO reset_tokens (token_hash, user_id, expires_at) VALUES (:t, :u, :exp)",
         {"t": sha256(token), "u": user["id"], "exp": _later(minutes=RESET_MINUTES)}),
    ])
    link = f"{page_url.rstrip('/')}/reset-password?token={token}"
    mailer.send(user["email"], "Case Twenty: reset your password",
                f"Hi {user['username']},\n\nSomeone (hopefully you) asked to reset your Case Twenty password.\n"
                f"Open this link within {RESET_MINUTES} minutes to choose a new one:\n\n{link}\n\n"
                "If you didn't ask for this, you can ignore this email.\n")


def reset_password(token: str, password: str) -> None:
    check_password(password)
    row = db.one("SELECT * FROM reset_tokens WHERE token_hash = :t", t=sha256(token or ""))
    if not row or row["used_at"] or row["expires_at"] < db.now():
        raise Problem("This reset link is invalid or has expired.")
    db.run_many([
        ("UPDATE users SET password_hash = :h WHERE id = :u", {"h": hash_password(password), "u": row["user_id"]}),
        ("UPDATE reset_tokens SET used_at = :now WHERE token_hash = :t", {"now": db.now(), "t": row["token_hash"]}),
        ("DELETE FROM sessions WHERE user_id = :u", {"u": row["user_id"]}),   # log out everywhere
    ])


# ── saved games ─────────────────────────────────────────────────────────────

def save_new_game(user_id: str, game_id: str, secret_id: str, category: str) -> None:
    db.run("INSERT INTO games (id, user_id, secret_id, category, created_at, updated_at) "
           "VALUES (:id, :u, :s, :c, :now, :now)", id=game_id, u=user_id, s=secret_id, c=category, now=db.now())


def game_row(user_id: str, game_id: str) -> dict | None:
    """The player's own game, or None (other players' games are invisible)."""
    return db.one("SELECT * FROM games WHERE id = :id AND user_id = :u", id=game_id, u=user_id)


def latest_playing(user_id: str) -> dict | None:
    return db.one("SELECT * FROM games WHERE user_id = :u AND status = 'playing' ORDER BY created_at DESC LIMIT 1",
                  u=user_id)


def record_move(view: dict) -> None:
    """Save the game after every move. Once a game has ended its result is saved once and never changed."""
    finished = view["status"] in ("won", "lost")
    hint_used = any(h["who"] == "host" and h["text"].startswith("Hint:") for h in view["history"])
    db.run("UPDATE games SET used = :used, status = :status, history_json = :history, hint_used = :hint, "
           "answer = :answer, updated_at = :now, finished_at = :finished "
           "WHERE id = :id AND status = 'playing'",
           used=view["used"], status=view["status"], history=json.dumps(view["history"]), hint=int(hint_used),
           answer=view["answer"] if finished else None, now=db.now(), finished=db.now() if finished else None,
           id=view["id"])


# ── points, stats, leaderboard ──────────────────────────────────────────────

def game_points(won: bool, used: int, max_moves: int = rules.MAX_QUESTIONS, streak_before: int = 0) -> dict:
    """Win: 10 points per move left (+10 for the winning move) and +20 per earlier win in a row (max +100)."""
    if not won:
        return {"base": 0, "streakBonus": 0, "total": 0}
    base = (max_moves - used + 1) * 10
    bonus = min(streak_before, 5) * 20
    return {"base": base, "streakBonus": bonus, "total": base + bonus}


def rank_title(points: int) -> str:
    return next(title for minimum, title in RANK_TITLES if points >= minimum)


def leaderboard(sort: str = "winRate") -> list[dict]:
    rows = db.all_rows("""
        SELECT u.id AS user_id, u.username, u.game_id,
               COUNT(*) AS played,
               SUM(CASE WHEN g.status = 'won' THEN 1 ELSE 0 END) AS wins,
               AVG(CASE WHEN g.status = 'won' THEN g.used END) AS avg_questions,
               MIN(CASE WHEN g.status = 'won' THEN g.used END) AS best
        FROM games g JOIN users u ON u.id = g.user_id
        WHERE g.status IN ('won', 'lost')
        GROUP BY u.id, u.username, u.game_id""")
    board = []
    for r in rows:
        played, wins = int(r["played"]), int(r["wins"] or 0)
        board.append({"rank": 0, "userId": r["user_id"], "username": r["username"], "inGameId": r["game_id"],
                      "played": played, "wins": wins, "losses": played - wins, "winRate": wins / played,
                      "avgQuestions": None if r["avg_questions"] is None else float(r["avg_questions"]),
                      "bestScore": None if r["best"] is None else int(r["best"])})
    avg = lambda r: r["avgQuestions"] if r["avgQuestions"] is not None else float("inf")  # noqa: E731
    keys = {
        "winRate": lambda r: (-r["winRate"], -r["wins"], avg(r)),
        "wins": lambda r: (-r["wins"], -r["winRate"], avg(r)),
        "avgQuestions": lambda r: (avg(r), -r["wins"], -r["winRate"]),
    }
    board.sort(key=keys.get(sort, keys["winRate"]))
    for i, r in enumerate(board, 1):
        r["rank"] = i
    return board


def profile(user: dict) -> dict:
    finished = db.all_rows("SELECT id, category, status, used, answer, hint_used, finished_at FROM games "
                           "WHERE user_id = :u AND status IN ('won', 'lost') ORDER BY finished_at", u=user["id"])
    streak = best_streak = points = 0
    recent = []
    for g in finished:
        won = g["status"] == "won"
        p = game_points(won, g["used"], rules.MAX_QUESTIONS, streak)
        streak = streak + 1 if won else 0
        best_streak = max(best_streak, streak)
        points += p["total"]
        recent.append({"apiGameId": g["id"], "category": g["category"], "status": g["status"], "used": g["used"],
                       "answer": g["answer"], "hintUsed": bool(g["hint_used"]), "finishedAt": g["finished_at"],
                       "points": p})
    wins = [g for g in finished if g["status"] == "won"]
    board = leaderboard("winRate")
    me = next((r for r in board if r["userId"] == user["id"]), None)
    return {
        "user": user,
        "stats": {
            "played": len(finished), "wins": len(wins), "losses": len(finished) - len(wins),
            "winRate": len(wins) / len(finished) if finished else 0,
            "avgQuestions": sum(g["used"] for g in wins) / len(wins) if wins else None,
            "bestScore": min(g["used"] for g in wins) if wins else None,
            "streak": streak, "bestStreak": best_streak, "points": points, "title": rank_title(points),
            "rank": me["rank"] if me else None, "totalPlayers": len(board),
        },
        "recent": list(reversed(recent))[:10],
    }
