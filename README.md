# Case Twenty

**Case Twenty** is a detective guessing game played against an AI. The AI host secretly picks something (an animal,
a plant, a food, a vehicle, an electronic device, an everyday object or a piece of furniture) and tells you only its
category. You have **20 moves** to work out what it is: ask yes/no questions, read the host's answers, pin your best
clues, use one hint, and name the secret before your energy runs out. Solve cases in fewer moves to earn more rank
points and climb the shared leaderboard.

**[⬇ Download Case Twenty](https://github.com/JohanIbrahim/case-twenty/releases/latest)** (Windows and Linux)

![The game](docs/screenshots/arena.png)

---

## Install and play

You don't need to install anything else: no Python, no Node.js, no database, no terminal. You only need your own
**OpenAI API key** ([get one here](https://platform.openai.com/api-keys)).

### 1. Download

Open the **[Releases page](https://github.com/JohanIbrahim/case-twenty/releases/latest)** and download the file for
your computer:

| Your computer | File to download |
|---|---|
| Windows 10 or 11 (64-bit) | `CaseTwenty-Setup-<version>.exe` |
| Linux (64-bit: Ubuntu 22.04 or newer, Debian 12 or newer) | `CaseTwenty-<version>.deb` |

### 2. Install

- **Windows:** double-click the `.exe`, then **Next**, **Next**, **Finish**. A Start-menu entry and a desktop shortcut
  are created.
  The installer isn't code-signed, so Windows may show **"Windows protected your PC"**: click **More info**, then
  **Run anyway**.
- **Linux:** double-click the `.deb` and click **Install** (or run `sudo apt install ./CaseTwenty-<version>.deb`).

### 3. Open the game

Start **Case Twenty** from the Start menu or the desktop icon (Windows), or from your applications menu (Linux).
A small window opens and your web browser shows the game. **Keep that window open while you play; closing it stops
the game.**

### 4. First time only: add your OpenAI key

![First-run settings](docs/screenshots/setup.png)

1. Paste your **OpenAI API key** and press **Test key**. When it says the key works, **Save and play** becomes available.
2. **Email (optional):** add an email address and its **app password** only if you want **Forgot password** to work.
   The app password is *not* your normal email password. Gmail: Google Account → Security → 2-Step Verification →
   App passwords. Press **Test email** to check it.
3. Press **Save and play**, or **Skip email** to play without email. Without an email, a forgotten password can't be
   recovered.

You can change these at any time with the **⚙ Settings** button.

### 5. Create an account and play

Click **Sign up**, choose a display name and a password (your Game ID is made for you, or press 🎲 for another one),
then **Start a new case**.

---

## The rules

- The host picks a secret and shows you its **category**.
- You have **20 moves**. Each of these costs one move:
  - **asking a question**: the host answers **yes**, **no**, **sometimes** or **unclear**;
  - **a wrong guess**: the host says it's not it;
  - **the hint**.
- **A right guess wins immediately.**
- **The hint** unlocks after 10 moves and can be used **once** per game.
- Questions and guesses must be **2 to 200 characters** long.
- When all 20 moves are used, the game is over and the secret is revealed.
- **Scoring:** a win earns 10 points for every move you had left (plus 10 for the winning move), plus a bonus of
  20 points for every win in a row before it (up to 100). Rank titles go from Rookie to Mastermind.
- Your account has a unique **Game ID** (like `#CT-7K4M2P`) that can never be changed. Email addresses and usernames
  are unique too (upper/lower case doesn't matter).

## Controls

| Action | How |
|---|---|
| Ask a question | type it, then press **Enter** or **Ask question** |
| Make a guess | type it, then press **Ctrl + Enter** or **Make guess** |
| Use the hint (after 10 moves) | the **Hint** button |
| Use a suggested question | click one of the **Ideas** (it goes into the box so you can edit it) |
| Pin a clue | the 📌 pin next to a clue on the **Detective board** |
| Sound on/off | the 🔈 speaker button at the top |
| Settings (key, email) | the ⚙ button at the top |
| Close a pop-up | **Esc** |
| Full screen | **F** (when you are not typing in a box), or **F11** |

## What it costs

The AI host uses **your own OpenAI key, so OpenAI charges your account**. With the default model (`gpt-4o-mini`) one
full game costs about **$[AVERAGE_COST_PER_GAME]** on average (measured over 20 games, see
[`submission/cost_report.md`](submission/cost_report.md)). That is roughly
**$[COST_OF_100_GAMES] for 100 games**. You can set a spending limit in your OpenAI account.

## Where your data is kept

Your accounts, scores and settings (including your OpenAI key) stay **on your computer**, in your own user folder:

| System | Folder |
|---|---|
| Windows | `%APPDATA%\CaseTwenty` (paste it into the File Explorer address bar) |
| Linux | `~/.config/case-twenty` |

The settings file can only be read by your own user account. The game never shows your full key in the browser.
Updating the game keeps your data.

## Uninstall

- **Windows:** Settings → Apps → **Case Twenty** → Uninstall (or Start menu → Case Twenty → Uninstall). It asks
  **"Also remove my data?"**: answer **No** (the default) to keep your accounts and settings for a later install.
- **Linux:** `sudo apt remove case-twenty`. Your data is kept; to remove it too, delete `~/.config/case-twenty`.

## Troubleshooting

| Problem | What to do |
|---|---|
| **The page doesn't open** | Make sure the Case Twenty window is still open. Open your browser at the address shown in that window (usually http://127.0.0.1:8401). |
| **"Windows protected your PC"** | Click **More info**, then **Run anyway**. |
| **Key rejected** ("OpenAI rejected your API key", "no credit left") | The settings pop-up opens by itself. Paste a working key and press **Test key**. Check that your OpenAI account has credit. |
| **"Can't reach OpenAI"** | Check your internet connection, then try again. |
| **Port in use** | Nothing to do: the game picks another free port by itself and shows the address in its window. |
| **I want to change my key or email** | Press the **⚙ Settings** button. |
| **I forgot my password** | Use **Forgot password?** on the login page. It only works if an email was added in Settings. |
| **Linux: the game doesn't start from the menu** | Run `case-twenty` in a terminal to see the message. |

---

**Developers:** see [DEVELOPING.md](DEVELOPING.md) (run from source, tests, building the installers) and
[ARCHITECTURE.md](ARCHITECTURE.md) (how the page talks to the backend).
