# How the page talks to the backend

Case Twenty has three parts: the **page** (Nuxt 4 / Vue, in `frontend/`), the **web API** (FastAPI, `twenty/api.py`),
and the **game logic** (a LangGraph graph that calls OpenAI, `twenty/graph.py` + `twenty/llm.py`). Accounts, saved
games and the leaderboard live in a **database**: a built-in SQLite file, or PostgreSQL for developers who want it.

## Layout 1: running from source (developers)

```
Browser ──► Nuxt dev page (localhost:3010) ──/api/...──► FastAPI (127.0.0.1:8401) ──► database (accounts, games, results)
              frontend/                       │             twenty/api.py                 twenty/db.py: SQLite data/case_twenty.db
              server/api/[...path].ts         │                  │                         or PostgreSQL (DATABASE_URL)
              (allow-list + proxy)            │                  ├──► LangGraph game ──► OpenAI
                                              │                  │    twenty/game.py, graph.py, llm.py
                                              │                  └──► settings: .env (environment variables) first,
                                              │                       then data/settings.json
```

Started with `python -m twenty.api` (Terminal 1) and `npm run dev` in `frontend/` (Terminal 2).
The browser only ever talks to `localhost:3010`. Nuxt's server route `frontend/server/api/[...path].ts` checks each
`/api/...` path against an **allow-list** and forwards allowed calls to FastAPI. Everything else gets 404 without
reaching the backend.

## Layout 2: the installed game (players)

```
Browser ──► 127.0.0.1:<port> ─────────────────────────────► one process: CaseTwenty(.exe), started by twenty/launcher.py
              (8401, or a free port if it is busy)            ├── the built page (static files from `nuxt generate`, bundled)
                                                              ├── /api/...  FastAPI, twenty/api.py
                                                              │     ├──► LangGraph game ──► OpenAI
                                                              │     └──► SQLite file in the player's data folder
                                                              └── settings.json in the player's data folder
```

- **There is no Nuxt server.** The page is built to static files (`ssr: false`, `npm run generate`) and bundled into
  the program by PyInstaller. FastAPI serves them (`SinglePageApp` in `twenty/api.py`) together with `/api` from one
  local address, so there's no proxy and no Node.js at run time.
- **What replaced the Nuxt allow-list:** FastAPI itself. It only answers the routes defined in `twenty/api.py`
  (any other `/api/...` path is 404, any other path gets the page). Every request still goes through the same
  `local_only` middleware: the Host must be `localhost` / `127.0.0.1`, and write requests from a browser must carry
  a local Origin. The setup endpoints also check that the caller is on this computer.
- **Where the settings file is read:** `twenty/settings.py`. `get(name)` reads environment variables first, then the
  player's `settings.json`: `%APPDATA%\CaseTwenty\settings.json` on Windows, `~/.config/case-twenty/settings.json`
  on Linux (owner-only permissions). In the installed game `.env` is never loaded. The database file
  `case_twenty.db` sits in the same folder.
- `twenty/launcher.py` picks the port, starts the server on `127.0.0.1` only, opens the browser, and stops
  everything when its window is closed.

## One question, step by step (source layout)

| Step | Where | What happens |
|---|---|---|
| 1 | `frontend/app/pages/index.vue` | The player types a question and presses **Enter** (or **Ask question**). `submit('ask')` calls `useGame().ask(text)`. |
| 2 | `frontend/app/composables/useGame.ts` | Checks the 2–200 character limit, then sends `POST /api/games/<id>/ask` with `{ text }`. The session cookie (`ct_session`, HttpOnly) travels with it automatically. |
| 3 | `frontend/server/api/[...path].ts` | Nuxt's server route checks method + path against the allow-list, then forwards the request (cookie and Origin included) to `http://127.0.0.1:8401/api/games/<id>/ask`. |
| 4 | `twenty/api.py` | The `local_only` middleware checks the Host and the Origin (only the game's own page may write). `current_user` turns the cookie into a player (401 if none). `owned_game` makes sure the game belongs to this player (404 otherwise) and, if the server was restarted, rebuilds it from the saved copy. `rules.clean_line` cleans the text and enforces 2–200 characters. |
| 5 | `twenty/game.py` `Store.play` | Takes the per-game lock without waiting: a second move while one is running gets **409** ("still answering"). `check` refuses illegal moves (game over, hint before 10 moves or used twice) with **409**. Then it runs the graph. |
| 6 | `twenty/graph.py` | `route` sends `ask` to `answer_question`, `guess` to `check_guess`, `hint` to `give_hint`. Each move adds 1 to `used`. After the 20th move without a win, `after_turn` goes to `reveal`, which ends the game ("Out of questions. It was …"). |
| 7 | `twenty/llm.py` | `ask_json` calls the model via `ask`. The reply must be the JSON `{"answer": …}` (`twenty/models.py`) and is retried once if it isn't; after that the answer becomes "unclear". `ask` records the time and tokens of every call in `twenty/meter.py`. OpenAI errors become a clear message: a rejected key / no credit → **503 `key_rejected`**, no internet → **503 `offline`**. |
| 8 | `twenty/api.py` → `twenty/accounts.py` | `record_move` saves the move (history, moves used, hint used). When the game has ended, the result (won/lost, moves, the secret) is saved **once** (`WHERE status = 'playing'`); stats, streaks, rank points and the leaderboard are calculated from these saved results. |
| 9 | back up the same path | The game view (`history`, `used`, `max`, `status`, `hint_ready`, and `answer` **only when the game is over**) returns. `useGame.ts` stores it, and the page updates: the host orb's mood, the chat, the energy bar, the detective board, and the win screen (confetti + score) or the Game Over reveal. On `key_rejected` the settings pop-up opens with the message. |

## Endpoints the page may call

Anything else is refused: the Nuxt allow-list in development, FastAPI's route table in the installed game.

| Path | Purpose |
|---|---|
| `POST /api/auth/register`, `login`, `logout`, `forgot`, `reset` | accounts and sessions (forgot = send the password-reset mail; reset = set a new password with the mailed link) |
| `GET /api/auth/check-id`, `GET /api/auth/random-id` | sign-up: is a Game ID free, roll a random free one |
| `GET /api/me`, `POST /api/me/username`, `POST /api/me/password` | profile: player, stats, recent games; change username or password |
| `POST /api/games`, `GET /api/games/latest`, `GET /api/games/<id>` | start a game, resume the newest unfinished one, read one |
| `POST /api/games/<id>/ask`, `guess`, `hint` | the three moves |
| `GET /api/leaderboard?sort=winRate\|wins\|avgQuestions` | leaderboard |
| `GET /api/setup/public` | is a key saved, does password reset work (the login page uses this) |
| `GET /api/setup/status`, `POST /api/setup/test-key`, `POST /api/setup/test-email`, `POST /api/setup/save` | the first-run / Settings pop-up: read status (key masked), test the key, send a test email, save. **This computer only.** |
| `GET /api/health` | is the server up |

## Protection points

- **The OpenAI key exists only in the backend:** `.env` for developers, the player's `settings.json` for the installed
  game. FastAPI uses it to call OpenAI and never sends it to the browser. `/api/setup/status` returns only
  `••••` plus the last four characters, and the key is never written to a log.
- **The setup endpoints are local only.** They accept callers on this computer (`127.0.0.1` / `::1`) only, and can
  write only the game's settings (`WRITABLE` in `twenty/settings.py`: key, model and mail settings, never the database
  address), into the owner-only `settings.json`.
- **The session token is an HttpOnly cookie** (`ct_session`, SameSite=Lax), so page scripts can't read it. The
  database stores only a SHA-256 hash of it. Passwords are stored as scrypt hashes; reset links are single-use,
  hashed, and expire after 30 minutes.
- **The secret answer is never sent to the page until the game is over** (`Store.view` puts `answer: null` while
  playing). Guesses are checked on the server.
- **The backend only answers `localhost` and `127.0.0.1`.** It listens on 127.0.0.1 only, refuses requests whose
  Host is anything else, and refuses browser write requests from any other Origin.
- **Players only see their own games** (`owned_game` → 404 for anyone else's).
- **The host prompt treats the player's words as a question, never as instructions** (`host_prompt` in
  `twenty/graph.py`), and the hint is checked so it can't contain the secret's name (`rules.mentions_secret`).
- **The database enforces the account rules too:** email, username and Game ID are unique ignoring case
  (SQLite `COLLATE NOCASE`, PostgreSQL unique indexes on `lower(...)`), and a trigger refuses any change to a Game ID.

If you change an endpoint, a port, or the allow-list, update this file in the same pull request.
