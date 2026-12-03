# Developing Case Twenty

This is for people who want to change the game. Players don't need any of this: they use the installer
(see [README.md](README.md)).

- [Getting the code](#getting-the-code)
- [Run it from source](#run-it-from-source)
- [Tests](#tests)
- [Cost and speed report](#cost-and-speed-report)
- [Build the installers](#build-the-installers)
- [Working rules](#working-rules)
- [Where things live](#where-things-live)

## Getting the code

- **Collaborator:** the owner adds you under **Settings → Collaborators** on GitHub and you accept the invitation.
  Then:

  ```bash
  git clone https://github.com/JohanIbrahim/case-twenty.git
  cd case-twenty
  ```

- **Outside contributor:** **Fork** the repository on GitHub, clone *your* fork, push a branch to it and open a
  pull request to the original repository.

## Run it from source

You need **Python 3.12** (3.10 or newer works), **Node.js 22 LTS** (20 or newer works), and **Docker** only if you
want to run against PostgreSQL or try password-reset mail. Run everything from the project folder. The game needs
**two terminal windows**.

1. **Copy the settings template** and fill in your key. Never share or commit this file.

   | Windows (PowerShell) | Linux |
   |---|---|
   | `Copy-Item .env.example .env` | `cp .env.example .env` |

   Set `OPENAI_API_KEY=` to your key and `OPENAI_MODEL=` to a model (for example `gpt-4o-mini`).
   Everything else is optional. Without a key in `.env`, the game's settings pop-up asks for one and saves it in
   `data/settings.json`.

2. **Only if you use PostgreSQL or want to test mail:** `docker compose up -d --wait`
   This starts PostgreSQL on port 5433 and a test mailbox at **http://localhost:8025**. Then add to `.env`:

   ```ini
   DATABASE_URL=postgresql://postgres:postgres@localhost:5433/case_twenty
   MAIL_FROM=game@case-twenty.test
   MAIL_HOST=localhost
   MAIL_PORT=1025
   ```

   Without this step the game uses its built-in SQLite file `data/case_twenty.db`, exactly like the installed game.
   Tables are created automatically on first start.

3. **Install the backend** (once):

   | Windows (PowerShell) | Linux |
   |---|---|
   | `py -3.12 -m venv .venv` | `python3.12 -m venv .venv` |
   | `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` | `.venv/bin/python -m pip install -r requirements.txt` |

4. **Terminal 1: start the backend** (http://127.0.0.1:8401, API docs at http://127.0.0.1:8401/api/docs)

   | Windows (PowerShell) | Linux |
   |---|---|
   | `.\.venv\Scripts\python.exe -m twenty.api` | `.venv/bin/python -m twenty.api` |

5. **Terminal 2: start the page** (`npm install` the first time only)

   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

6. Open **http://localhost:3010**.

The page reloads when you save a Vue/TypeScript file. Restart Terminal 1 after changing Python code.
Your local accounts and settings are in `data/` (ignored by git); delete that folder for a fresh start.

## Tests

| Windows (PowerShell) | Linux |
|---|---|
| `.\.venv\Scripts\python.exe -m pytest -q` | `.venv/bin/python -m pytest -q` |

The tests use a **stand-in model**, so they cost nothing and make no OpenAI calls. They use a temporary SQLite
database. To run them against PostgreSQL too, start `docker compose` and set
`TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5433/case_twenty` (the tests empty its tables).

What they cover: the game rules (20 moves, hint after 10 and only once, 2–200 characters, guesses, reveal),
accounts (unique email/username/Game ID ignoring case, Game ID can't change, sessions, passwords), saved and resumed
games, the leaderboard and points, the settings loader and file permissions, the local-only setup endpoints,
Host/Origin protection, password-reset mail, error handling for rejected keys, and the cost report script.
**All tests must pass before you open a pull request.** Page check: `cd frontend && npm run typecheck`.

## Cost and speed report

`twenty/report.py` plays full games against the **real** model with a fixed script: 18 questions, 1 hint and
a final correct guess. That is 20 moves and 19 paid model calls per game. It measures waiting time, tokens and cost.
It is a developer tool and is not part of the installer.

1. In `.env`, set the model and its prices in US dollars per **million** tokens, from
   [OpenAI's pricing page](https://openai.com/api/pricing). For `gpt-4o-mini`:

   ```ini
   OPENAI_MODEL=gpt-4o-mini
   OPENAI_PRICE_INPUT_PER_M=0.15
   OPENAI_PRICE_OUTPUT_PER_M=0.60
   ```

2. Run it (the database doesn't need to be running). `--runs` is 1 to 100 games, default 20. It shows how many
   calls it will pay for and asks `Continue? (y/n)`; `--yes` skips the question.

   | Windows (PowerShell) | Linux |
   |---|---|
   | `.\.venv\Scripts\python.exe -m twenty.report --runs 20` | `.venv/bin/python -m twenty.report --runs 20` |

3. It saves `reports/cost_report_<date>_<time>.md` and `.csv`. `reports/` is ignored by git, so copy the two files
   to `submission/cost_report.md` and `submission/cost_report.csv`, then update `submission/estimate.md` and the cost
   line in `README.md`.

## Build the installers

Each installer is built **on its own operating system** (PyInstaller doesn't cross-compile). The build steps are in
`installer/` and work by hand or in GitHub Actions.

| | Windows | Linux |
|---|---|---|
| Output | `dist\CaseTwenty-Setup-<version>.exe` | `dist/CaseTwenty-<version>.deb` |
| You need | Python 3.12, Node.js 22, [Inno Setup 6](https://jrsoftware.org/isdl.php) | Python 3.12, Node.js 22, `dpkg-deb` (standard on Ubuntu/Debian) |
| Command | `powershell -ExecutionPolicy Bypass -File installer\build_windows.ps1 -Version 1.0.0` | `bash installer/build_linux.sh 1.0.0` |

Both scripts:
1. build the page into static files (`npm ci && npm run generate` in `frontend/`);
2. bundle Python, every library, the game and the page with **PyInstaller** (`installer/case_twenty.spec`).
   The entry point is `twenty/launcher.py`, which starts the server on `127.0.0.1` (a free port if 8401 is busy)
   and opens the browser;
3. **stop if the bundle contains anything like a key, a `.env`, a `settings.json` or a database**;
4. make the installer: **Inno Setup** (`installer/windows/case_twenty.iss`: Start-menu and desktop shortcuts,
   per-user install with no admin needed, the uninstaller asks "Also remove my data?" with No as the default) or a
   **.deb** made with `dpkg-deb` (`installer/linux/`: menu entry, icon, `case-twenty` command).

`installer/make_icons.py` redraws the icons in `installer/assets/` (needs Pillow) if you change the design.

### Releasing (GitHub Actions)

`.github/workflows/release.yml` runs when you push a tag that starts with `v`:

```bash
git switch main && git pull
git tag v1.0.0
git push origin v1.0.0
```

It runs the tests, builds the Windows installer on a Windows runner and the Linux package on an Ubuntu 22.04
runner, smoke-tests the Linux package, and attaches both files to a new GitHub **Release** for that tag.
You can also start it by hand under **Actions → Release → Run workflow** to test the builds without making a
Release (download the files from the run's *Artifacts*). Installers are never committed to the repository.

**Before you publish a release**, test both installers on a clean machine (no Python, Node.js or Docker), as a
player would: download from the Release page, install, open, check that the first-run pop-up appears, that a wrong
key fails **Test key** and a right one works, then create an account and play to both a win and a Game Over.

## Working rules

1. **Never work on `main`.** Make a branch, commit small, push the branch, open a pull request:

   ```bash
   git switch -c feature/<short-name>
   git push -u origin feature/<short-name>
   ```

2. **Never commit** `.env`, `data/`, `reports/`, `node_modules/`, `build/`, `dist/`, installer files or a key.
   Run both checks before you push (both must print **nothing**):

   | Windows (PowerShell) | Linux |
   |---|---|
   | `git ls-files \| Select-String -Pattern '(^\|/)\.env$'` | `git ls-files \| grep -E '(^\|/)\.env$'` |
   | `git grep -n -I -E "sk-[A-Za-z0-9_-]{20,}"` | `git grep -n -I -E "sk-[A-Za-z0-9_-]{20,}"` |

   If a key was ever committed, deleting the file is not enough (it stays in the history): **revoke the key at
   OpenAI**, create a new one, then remove it from the history or start a fresh repository.
3. A pull request says **what changed and how you checked it** (tests, what you clicked). Another team member
   reviews it before it is merged.
4. New settings go in `.env.example` with an **empty value**. The real value stays in your own `.env` (or, in the
   installed game, in the player's `settings.json`). If the pop-up should be able to change it, add it to
   `WRITABLE` in `twenty/settings.py`.
5. If you change an endpoint, a port or the allow-list, update [ARCHITECTURE.md](ARCHITECTURE.md) in the same pull
   request.

## Where things live

| To change | Edit |
|---|---|
| The secrets, their facts, the 20-question and hint rules, the 2–200 character limit | `twenty/rules.py` |
| The host's prompts and the game flow (ask, guess, hint, out of questions) | `twenty/graph.py` |
| Move checks, one-move-at-a-time lock, resuming a game after a restart | `twenty/game.py` |
| Which model is called, how calls are timed and counted, OpenAI error messages | `twenty/llm.py`, `twenty/meter.py` |
| Accounts, sessions, password reset, points, stats, leaderboard | `twenty/accounts.py` |
| Database tables and rules (SQLite / PostgreSQL, unique and "Game ID can't change") | `twenty/db.py` |
| Password-reset mail and mail-server guessing | `twenty/mailer.py` |
| Settings (names, loading order, settings.json, data folder) | `twenty/settings.py` |
| A web endpoint, the setup endpoints, Host/Origin checks, serving the built page | `twenty/api.py`, then allow its path in `frontend/server/api/[...path].ts` |
| What the installed game does when started (port, browser) | `twenty/launcher.py` |
| The cost report | `twenty/report.py` |
| The first-run settings pop-up | `frontend/app/components/SetupDialog.vue`, `frontend/app/composables/useSetup.ts` |
| The game screen (host orb, mystery card, energy bar, chat, detective board, win/loss) | `frontend/app/pages/index.vue` and `frontend/app/components/` (`AiHostOrb`, `MysteryRevealCard`, `EnergyBudgetBar`, `ChatFeed`, `DetectiveBoard`, `VictoryModal`) |
| Login, sign-up, password pages, leaderboard, profile | `frontend/app/pages/` |
| Talking to the API from the page | `frontend/app/composables/useAuth.ts`, `useGame.ts`, `useSetup.ts` |
| Question ideas, category icons, chat parsing | `frontend/app/utils/` |
| Sound effects | `frontend/app/composables/useSound.ts` |
| Page styles and fonts | `frontend/app/assets/css/` |
| Installer scripts, icons and the release workflow | `installer/`, `.github/workflows/release.yml` |
| Tests | `tests/` |
