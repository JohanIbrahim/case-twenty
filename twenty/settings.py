"""One settings loader for everyone.

Order: environment variables first (developers, usually loaded from .env), then the player's
settings.json (written by the first-run pop-up in the installed game), then built-in defaults.
Setting names are the same everywhere and match .env.example.
"""
import json
import logging
import os
import re
import sys
import tempfile
from pathlib import Path

APP_NAME = "Case Twenty"
FROZEN = getattr(sys, "frozen", False)          # True inside the PyInstaller build
ROOT = Path(__file__).resolve().parents[1]       # project folder when running from source

if not FROZEN:
    try:
        from dotenv import load_dotenv
        load_dotenv(ROOT / ".env")                # never overrides variables that are already set
    except ImportError:
        pass

logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

KEYS = (
    "OPENAI_API_KEY", "OPENAI_MODEL", "OPENAI_PRICE_INPUT_PER_M", "OPENAI_PRICE_OUTPUT_PER_M",
    "DATABASE_URL", "API_PORT",
    "MAIL_FROM", "MAIL_PASSWORD", "MAIL_HOST", "MAIL_PORT", "MAIL_SECURITY",
)
DEFAULTS = {"OPENAI_MODEL": "gpt-4o-mini", "API_PORT": "8401"}
# Template values that mean "not filled in yet"
PLACEHOLDERS = {"sk-your-key-here", "sk-...", "your-key-here"}
# Only these can be written by the pop-up (never the database address or anything else)
WRITABLE = ("OPENAI_API_KEY", "OPENAI_MODEL", "MAIL_FROM", "MAIL_PASSWORD", "MAIL_HOST", "MAIL_PORT")


class MissingKey(RuntimeError):
    """No OpenAI key yet: the first-run pop-up has to collect one."""


def data_dir() -> Path:
    """Where settings.json and the embedded database live.

    Installed game: %APPDATA%\\CaseTwenty (Windows) or ~/.config/case-twenty (Linux).
    From source: <project>/data, so developers never mix their data with an installed copy.
    TWENTY_DATA_DIR overrides both (used by the tests).
    """
    override = os.environ.get("TWENTY_DATA_DIR")
    if override:
        path = Path(override)
    elif not FROZEN:
        path = ROOT / "data"
    elif sys.platform == "win32":
        path = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming") / "CaseTwenty"
    else:
        path = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "case-twenty"
    path.mkdir(parents=True, exist_ok=True)
    try:
        path.chmod(0o700)
    except OSError:
        pass
    return path


def settings_path() -> Path:
    return data_dir() / "settings.json"


def load_file() -> dict:
    try:
        data = json.loads(settings_path().read_text(encoding="utf-8"))
        return {k: str(v) for k, v in data.items() if k in KEYS and v not in (None, "")}
    except (OSError, ValueError):
        return {}


def get(name: str, default: str | None = None) -> str | None:
    value = os.environ.get(name, "").strip().strip('"')
    if value and value not in PLACEHOLDERS:
        return value
    value = load_file().get(name, "").strip()
    if value and value not in PLACEHOLDERS:
        return value
    return default if default is not None else DEFAULTS.get(name)


def save(updates: dict) -> None:
    """Merge `updates` into settings.json (owner-only file). Empty values remove a setting."""
    current = load_file()
    for name, value in updates.items():
        if name not in WRITABLE:
            raise ValueError(f"{name} cannot be changed from the game")
        value = "" if value is None else str(value).strip()
        if value:
            current[name] = value
        else:
            current.pop(name, None)
    target = settings_path()
    fd, tmp = tempfile.mkstemp(dir=target.parent, prefix=".settings-", suffix=".tmp")
    try:
        os.chmod(tmp, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(current, handle, indent=2)
        os.replace(tmp, target)
        os.chmod(target, 0o600)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def masked(secret: str | None) -> str | None:
    """What the browser may see of a secret: the last four characters only."""
    if not secret:
        return None
    return "••••" + secret[-4:]


def openai_settings() -> dict:
    key = get("OPENAI_API_KEY")
    if not key:
        raise MissingKey("No OpenAI API key yet. Add it in the game's Settings (or OPENAI_API_KEY in .env).")
    return {"api_key": key, "model": get("OPENAI_MODEL")}


def prices():
    try:
        return {"input": float(get("OPENAI_PRICE_INPUT_PER_M") or ""),
                "output": float(get("OPENAI_PRICE_OUTPUT_PER_M") or "")}
    except ValueError:
        return None


def clean_text(text: str):
    return re.sub(r"\s+", " ", re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", text)).strip()
