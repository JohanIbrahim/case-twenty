"""Database: an embedded SQLite file by default, PostgreSQL if DATABASE_URL points at one.

Rules enforced by the database itself (both engines):
  * email, username and Game ID are unique ignoring upper/lower case
    (SQLite: COLLATE NOCASE, PostgreSQL: unique indexes on lower(...))
  * a Game ID can never be changed (a trigger refuses the update)
"""
import threading
from datetime import datetime, timezone

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError  # noqa: F401  (re-exported for accounts.py)

from twenty import settings

SQLITE_SCHEMA = [
    """CREATE TABLE IF NOT EXISTS users (
        id            TEXT PRIMARY KEY,
        email         TEXT NOT NULL COLLATE NOCASE,
        username      TEXT NOT NULL COLLATE NOCASE,
        game_id       TEXT NOT NULL COLLATE NOCASE,
        password_hash TEXT NOT NULL,
        created_at    TEXT NOT NULL,
        CONSTRAINT users_email_unique    UNIQUE (email),
        CONSTRAINT users_username_unique UNIQUE (username),
        CONSTRAINT users_game_id_unique  UNIQUE (game_id)
    )""",
    """CREATE TRIGGER IF NOT EXISTS users_game_id_locked
       BEFORE UPDATE OF game_id ON users
       WHEN NEW.game_id IS NOT OLD.game_id
       BEGIN SELECT RAISE(ABORT, 'Game ID cannot be changed'); END""",
]
POSTGRES_SCHEMA = [
    """CREATE TABLE IF NOT EXISTS users (
        id            TEXT PRIMARY KEY,
        email         TEXT NOT NULL,
        username      TEXT NOT NULL,
        game_id       TEXT NOT NULL,
        password_hash TEXT NOT NULL,
        created_at    TEXT NOT NULL
    )""",
    "CREATE UNIQUE INDEX IF NOT EXISTS users_email_unique    ON users (lower(email))",
    "CREATE UNIQUE INDEX IF NOT EXISTS users_username_unique ON users (lower(username))",
    "CREATE UNIQUE INDEX IF NOT EXISTS users_game_id_unique  ON users (lower(game_id))",
    """CREATE OR REPLACE FUNCTION users_game_id_locked() RETURNS trigger AS $$
       BEGIN
         IF NEW.game_id IS DISTINCT FROM OLD.game_id THEN RAISE EXCEPTION 'Game ID cannot be changed'; END IF;
         RETURN NEW;
       END $$ LANGUAGE plpgsql""",
    "DROP TRIGGER IF EXISTS users_game_id_locked ON users",
    """CREATE TRIGGER users_game_id_locked BEFORE UPDATE ON users
       FOR EACH ROW EXECUTE FUNCTION users_game_id_locked()""",
]
# The same on both engines
COMMON_SCHEMA = [
    """CREATE TABLE IF NOT EXISTS sessions (
        token_hash TEXT PRIMARY KEY,
        user_id    TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        created_at TEXT NOT NULL,
        expires_at TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS games (
        id           TEXT PRIMARY KEY,
        user_id      TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        secret_id    TEXT NOT NULL,
        category     TEXT NOT NULL,
        status       TEXT NOT NULL DEFAULT 'playing',
        used         INTEGER NOT NULL DEFAULT 0,
        hint_used    INTEGER NOT NULL DEFAULT 0,
        history_json TEXT NOT NULL DEFAULT '[]',
        answer       TEXT,
        created_at   TEXT NOT NULL,
        updated_at   TEXT NOT NULL,
        finished_at  TEXT
    )""",
    "CREATE INDEX IF NOT EXISTS games_user_status ON games (user_id, status)",
    """CREATE TABLE IF NOT EXISTS reset_tokens (
        token_hash TEXT PRIMARY KEY,
        user_id    TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        expires_at TEXT NOT NULL,
        used_at    TEXT
    )""",
]

_engine: Engine | None = None
_engine_url: str | None = None
_lock = threading.Lock()


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def database_url() -> str:
    url = settings.get("DATABASE_URL")
    if not url:
        return f"sqlite:///{settings.data_dir() / 'case_twenty.db'}"
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


def engine() -> Engine:
    """Create (once) and return the engine; tables are created on first use."""
    global _engine, _engine_url
    url = database_url()
    with _lock:
        if _engine is not None and _engine_url == url:
            return _engine
        if _engine is not None:
            _engine.dispose()
        if url.startswith("sqlite"):
            new = create_engine(url, connect_args={"check_same_thread": False, "timeout": 15})

            @event.listens_for(new, "connect")
            def _sqlite_pragmas(conn, _record):
                cur = conn.cursor()
                cur.execute("PRAGMA foreign_keys = ON")
                cur.execute("PRAGMA journal_mode = WAL")
                cur.close()
        else:
            new = create_engine(url, pool_pre_ping=True)
        schema = (SQLITE_SCHEMA if new.dialect.name == "sqlite" else POSTGRES_SCHEMA) + COMMON_SCHEMA
        with new.begin() as conn:
            for statement in schema:
                conn.execute(text(statement))
        _engine, _engine_url = new, url
        return new


def reset_engine() -> None:
    """Forget the current engine (tests switch databases)."""
    global _engine, _engine_url
    with _lock:
        if _engine is not None:
            _engine.dispose()
        _engine = _engine_url = None


def one(sql: str, **params) -> dict | None:
    with engine().connect() as conn:
        row = conn.execute(text(sql), params).mappings().first()
        return dict(row) if row else None


def all_rows(sql: str, **params) -> list[dict]:
    with engine().connect() as conn:
        return [dict(r) for r in conn.execute(text(sql), params).mappings().all()]


def run(sql: str, **params) -> int:
    with engine().begin() as conn:
        return conn.execute(text(sql), params).rowcount


def run_many(statements: list[tuple[str, dict]]) -> None:
    """Several writes in one transaction."""
    with engine().begin() as conn:
        for sql, params in statements:
            conn.execute(text(sql), params)
