"""Case Twenty web API (FastAPI).

Run from source:   python -m twenty.api          (http://127.0.0.1:8401, the Nuxt dev page proxies /api here)
Installed game:    twenty/launcher.py serves this API *and* the built page from one local address.

Protection:
  * only answers requests addressed to localhost / 127.0.0.1 (Host check)
  * write requests from a browser must come from a local page (Origin check)
  * the setup endpoints (OpenAI key, email) accept requests from this computer only
  * the session is an HttpOnly cookie; the OpenAI key and the secret answer never reach the browser
"""
import json
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import Depends, FastAPI, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from twenty import accounts, db, llm, mailer, rules, settings
from twenty.game import Busy, Store

COOKIE = "ct_session"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "[::1]"}
store = Store()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.engine()                      # create the tables on start-up
    yield


# No Swagger/OpenAPI pages: only the routes below answer, everything else under /api is 404.
app = FastAPI(title=settings.APP_NAME, lifespan=lifespan, docs_url=None, openapi_url=None, redoc_url=None)


# ── errors → JSON {detail, code} ────────────────────────────────────────────

def _error(status: int, message: str, code: str | None = None) -> JSONResponse:
    return JSONResponse({"detail": message, "code": code}, status_code=status)


@app.exception_handler(accounts.Problem)
async def _problem(_r, error: accounts.Problem):
    return _error(error.status, str(error), "reset_off" if isinstance(error, accounts.ResetOff) else None)


@app.exception_handler(rules.BadMove)
async def _bad_move(_r, error):
    return _error(409, str(error), "bad_move")


@app.exception_handler(Busy)
async def _busy(_r, error):
    return _error(409, str(error), "busy")


@app.exception_handler(llm.KeyProblem)
async def _key_problem(_r, error):
    return _error(503, str(error), "key_rejected")       # the page reopens the settings pop-up


@app.exception_handler(settings.MissingKey)
async def _missing_key(_r, error):
    return _error(503, str(error), "setup_needed")


@app.exception_handler(llm.Offline)
async def _offline(_r, error):
    return _error(503, str(error), "offline")


# ── local-only guards ───────────────────────────────────────────────────────

def _hostname(value: str | None) -> str:
    if not value:
        return ""
    return (urlsplit(value if "//" in value else f"//{value}").hostname or "").lower()


@app.middleware("http")
async def local_only(request: Request, call_next):
    if _hostname(request.headers.get("host")) not in LOCAL_HOSTS:
        return _error(400, "This game only answers on localhost.")
    origin = request.headers.get("origin")
    if request.method not in ("GET", "HEAD", "OPTIONS") and origin and _hostname(origin) not in LOCAL_HOSTS:
        return _error(403, "Requests must come from the game's own page.")
    return await call_next(request)


def this_computer(request: Request):
    """Setup endpoints: only a program on this computer may read or change the key and email."""
    client = request.client.host if request.client else ""
    if client not in LOCAL_HOSTS:
        raise accounts.Problem("Settings can only be changed on this computer.", 403)


def page_url(request: Request) -> str:
    origin = request.headers.get("origin")
    if origin and _hostname(origin) in LOCAL_HOSTS:
        return origin
    return str(request.base_url).rstrip("/")


# ── session helpers ─────────────────────────────────────────────────────────

def current_user(request: Request) -> dict:
    user = accounts.user_for_session(request.cookies.get(COOKIE))
    if not user:
        raise accounts.Problem("Please log in.", 401)
    return user


def start_session(response: Response, user: dict) -> None:
    response.set_cookie(COOKIE, accounts.new_session(user["id"]), max_age=accounts.SESSION_DAYS * 86400,
                        httponly=True, samesite="lax", path="/")


# ── request bodies ──────────────────────────────────────────────────────────

class Register(BaseModel):
    email: str
    username: str
    password: str
    inGameId: str | None = None


class Login(BaseModel):
    email: str
    password: str


class Email(BaseModel):
    email: str


class Reset(BaseModel):
    token: str
    password: str


class Username(BaseModel):
    username: str


class PasswordChange(BaseModel):
    currentPassword: str
    newPassword: str


class Line(BaseModel):
    text: str


class KeyTest(BaseModel):
    key: str | None = None          # empty: test the saved key
    model: str | None = None


class MailTest(BaseModel):
    mail_from: str
    mail_password: str | None = None   # empty: use the saved one
    mail_host: str | None = None
    mail_port: str | None = None


class SetupSave(BaseModel):
    key: str | None = None
    model: str | None = None
    mail_from: str | None = None
    mail_password: str | None = None
    mail_host: str | None = None
    mail_port: str | None = None
    skip_email: bool = False


# ── setup (first-run pop-up) ────────────────────────────────────────────────

def setup_status() -> dict:
    key = settings.get("OPENAI_API_KEY")
    cfg = mailer.current()
    guessed = mailer.guess(cfg["from"])
    return {
        "configured": bool(key),
        "keyHint": settings.masked(key),            # never the key itself
        "model": settings.get("OPENAI_MODEL"),
        "emailEnabled": mailer.enabled(),
        "mailFrom": cfg["from"],
        "mailPasswordSaved": bool(cfg["password"]),
        "mailHost": settings.get("MAIL_HOST"),
        "mailPort": settings.get("MAIL_PORT"),
        "provider": guessed["provider"] if guessed else None,
    }


@app.get("/api/setup/status", dependencies=[Depends(this_computer)])
def get_setup_status():
    return setup_status()


@app.post("/api/setup/test-key", dependencies=[Depends(this_computer)])
def post_test_key(body: KeyTest):
    key = (body.key or "").strip() or settings.get("OPENAI_API_KEY")
    if not key:
        raise accounts.Problem("Paste your OpenAI API key first.")
    ok, message = llm.test_key(key, (body.model or "").strip() or settings.get("OPENAI_MODEL"))
    return {"ok": ok, "message": message}


@app.post("/api/setup/test-email", dependencies=[Depends(this_computer)])
def post_test_email(body: MailTest):
    password = body.mail_password or settings.get("MAIL_PASSWORD")
    ok, message = mailer.send_test(accounts.clean_email(body.mail_from), password, body.mail_host, body.mail_port)
    return {"ok": ok, "message": message}


@app.post("/api/setup/save", dependencies=[Depends(this_computer)])
def post_setup_save(body: SetupSave):
    updates: dict = {}
    key = (body.key or "").strip()
    if key:
        if not key.startswith("sk-") or len(key) < 20:
            raise accounts.Problem("That doesn't look like an OpenAI API key (it starts with sk-).")
        updates["OPENAI_API_KEY"] = key
    elif not settings.get("OPENAI_API_KEY"):
        raise accounts.Problem("An OpenAI API key is required to play.")
    if body.model is not None:
        updates["OPENAI_MODEL"] = body.model.strip()
    if body.skip_email:
        updates.update({"MAIL_FROM": "", "MAIL_PASSWORD": "", "MAIL_HOST": "", "MAIL_PORT": ""})
    elif body.mail_from is not None:
        updates["MAIL_FROM"] = accounts.clean_email(body.mail_from) if body.mail_from.strip() else ""
        if body.mail_password:
            updates["MAIL_PASSWORD"] = body.mail_password
        updates["MAIL_HOST"] = (body.mail_host or "").strip()
        updates["MAIL_PORT"] = (body.mail_port or "").strip()
    settings.save(updates)
    return setup_status()


@app.get("/api/setup/public")
def get_setup_public():
    """What the login page may know: whether a key is set and whether password reset works."""
    return {"configured": bool(settings.get("OPENAI_API_KEY")), "emailEnabled": mailer.enabled()}


# ── accounts ────────────────────────────────────────────────────────────────

@app.post("/api/auth/register")
def post_register(body: Register, response: Response):
    user = accounts.register(body.email, body.username, body.password, body.inGameId)
    start_session(response, user)
    return {"user": user}


@app.post("/api/auth/login")
def post_login(body: Login, response: Response):
    user = accounts.login(body.email, body.password)
    start_session(response, user)
    return {"user": user}


@app.post("/api/auth/logout")
def post_logout(request: Request, response: Response):
    accounts.end_session(request.cookies.get(COOKIE))
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}


@app.post("/api/auth/forgot")
def post_forgot(body: Email, request: Request):
    accounts.forgot_password(body.email, page_url(request))
    return {"ok": True, "message": "If that email has an account, a reset link has been sent."}


@app.post("/api/auth/reset")
def post_reset(body: Reset):
    accounts.reset_password(body.token, body.password)
    return {"ok": True}


@app.get("/api/auth/check-id")
def get_check_id(id: str = ""):
    return accounts.game_id_available(id)


@app.get("/api/auth/random-id")
def get_random_id():
    return {"id": accounts.random_game_id()}


@app.get("/api/me")
def get_me(user: dict = Depends(current_user)):
    return accounts.profile(user)


@app.post("/api/me/username")
def post_username(body: Username, user: dict = Depends(current_user)):
    return {"user": accounts.change_username(user["id"], body.username)}


@app.post("/api/me/password")
def post_password(body: PasswordChange, user: dict = Depends(current_user)):
    accounts.change_password(user["id"], body.currentPassword, body.newPassword)
    return {"ok": True}


@app.get("/api/leaderboard")
def get_leaderboard(sort: str = "winRate", user: dict = Depends(current_user)):
    sort = sort if sort in ("winRate", "wins", "avgQuestions") else "winRate"
    return {"sort": sort, "rows": accounts.leaderboard(sort)[:100]}


# ── games ───────────────────────────────────────────────────────────────────

def owned_game(user: dict, game_id: str) -> dict:
    row = accounts.game_row(user["id"], game_id)
    if not row:
        raise accounts.Problem("Game not found.", 404)
    if not store.knows(game_id):       # the game was restarted since: rebuild it from the saved copy
        store.restore(game_id, row["secret_id"], json.loads(row["history_json"]), row["used"],
                      bool(row["hint_used"]), row["status"])
    return row


@app.post("/api/games")
def post_game(user: dict = Depends(current_user)):
    game_id = store.create()
    view = store.view(game_id)
    accounts.save_new_game(user["id"], game_id, store.secrets[game_id], view["category"])
    return view


@app.get("/api/games/latest")
def get_latest(user: dict = Depends(current_user)):
    row = accounts.latest_playing(user["id"])
    if not row:
        return None
    owned_game(user, row["id"])
    return store.view(row["id"])


@app.get("/api/games/{game_id}")
def get_game(game_id: str, user: dict = Depends(current_user)):
    owned_game(user, game_id)
    return store.view(game_id)


def move(user: dict, game_id: str, action: str, text: str | None = None):
    owned_game(user, game_id)
    turn = {"action": action}
    if text is not None:
        turn["text"] = rules.clean_line(text)
    view = store.play(game_id, turn)
    accounts.record_move(view)          # saves the move; a finished game's result is saved once
    return view


@app.post("/api/games/{game_id}/ask")
def post_ask(game_id: str, body: Line, user: dict = Depends(current_user)):
    return move(user, game_id, "ask", body.text)


@app.post("/api/games/{game_id}/guess")
def post_guess(game_id: str, body: Line, user: dict = Depends(current_user)):
    return move(user, game_id, "guess", body.text)


@app.post("/api/games/{game_id}/hint")
def post_hint(game_id: str, user: dict = Depends(current_user)):
    return move(user, game_id, "hint")


@app.get("/api/health")
def health():
    return {"ok": True}


# ── the built page (installed game, or after `nuxt generate`) ───────────────

def page_folder() -> Path | None:
    if settings.FROZEN:
        candidate = Path(getattr(sys, "_MEIPASS", ".")) / "web"
    else:
        candidate = settings.ROOT / "frontend" / ".output" / "public"
    return candidate if (candidate / "index.html").exists() else None


class SinglePageApp(StaticFiles):
    """Serve the built page; unknown paths (e.g. /leaderboard after a refresh) get the app shell."""

    async def get_response(self, path: str, scope):
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as error:
            if error.status_code != 404 or path.startswith("api"):
                raise
            shell = Path(self.directory) / "200.html"
            return FileResponse(shell if shell.exists() else Path(self.directory) / "index.html")


_page = page_folder()
if _page:
    app.mount("/", SinglePageApp(directory=_page, html=True), name="page")


def main() -> None:
    import uvicorn
    port = int(settings.get("API_PORT"))
    print(f"Case Twenty API on http://127.0.0.1:{port}  (page: {'built-in' if _page else 'run the Nuxt dev server'})")
    uvicorn.run(app, host="127.0.0.1", port=port)


if __name__ == "__main__":
    main()
