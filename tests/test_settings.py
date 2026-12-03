import json
import os
import stat
import sys

import pytest

from twenty import settings


def test_environment_variable_wins_over_settings_file(monkeypatch):
    settings.save({"OPENAI_MODEL": "from-file"})
    assert settings.get("OPENAI_MODEL") == "from-file"
    monkeypatch.setenv("OPENAI_MODEL", "from-env")
    assert settings.get("OPENAI_MODEL") == "from-env"


def test_defaults_apply_when_nothing_is_set():
    assert settings.get("OPENAI_MODEL") == "gpt-4o-mini"
    assert settings.get("OPENAI_API_KEY") is None
    with pytest.raises(settings.MissingKey):
        settings.openai_settings()


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX permissions")
def test_settings_file_is_owner_only():
    settings.save({"OPENAI_API_KEY": "sk-secret-1234"})
    mode = stat.S_IMODE(os.stat(settings.settings_path()).st_mode)
    assert mode == 0o600
    assert json.loads(settings.settings_path().read_text())["OPENAI_API_KEY"] == "sk-secret-1234"


def test_only_game_settings_can_be_written():
    with pytest.raises(ValueError):
        settings.save({"DATABASE_URL": "postgresql://evil"})


def test_masked_shows_only_last_four_characters():
    assert settings.masked("sk-abcdefgh1234") == "••••1234"
    assert settings.masked(None) is None


def test_template_placeholder_key_counts_as_missing(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-your-key-here")
    assert settings.get("OPENAI_API_KEY") is None
    with pytest.raises(settings.MissingKey):
        settings.openai_settings()
