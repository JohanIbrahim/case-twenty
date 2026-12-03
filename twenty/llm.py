import json
import re
import time

import openai
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, ValidationError

from twenty.meter import meter
from twenty.settings import openai_settings


class BadReply(RuntimeError):
    """The model answered, but not with the JSON we asked for (even after a retry)."""


class KeyProblem(RuntimeError):
    """OpenAI refused the key (wrong, revoked, no credit, model not allowed). The player must fix Settings."""


class Offline(RuntimeError):
    """OpenAI could not be reached (no internet, timeout, OpenAI down)."""


_cache: dict[tuple, ChatOpenAI] = {}


def get_llm() -> ChatOpenAI:
    options = openai_settings()
    key = (options["api_key"], options["model"])
    if key not in _cache:          # a new key or model from Settings takes effect immediately
        _cache.clear()
        _cache[key] = ChatOpenAI(model=options["model"], api_key=options["api_key"],
                                 temperature=1, timeout=30, max_retries=1)
    return _cache[key]


def translate(error: Exception) -> Exception:
    """Turn OpenAI errors into the two kinds the game shows to the player."""
    if isinstance(error, openai.AuthenticationError):
        return KeyProblem("OpenAI rejected your API key. It may be wrong or revoked: update it in Settings.")
    if isinstance(error, openai.PermissionDeniedError):
        return KeyProblem("Your OpenAI key isn't allowed to use this model. Change the key or model in Settings.")
    if isinstance(error, openai.NotFoundError):
        return KeyProblem("OpenAI doesn't know this model name. Check the model in Settings.")
    if isinstance(error, openai.RateLimitError):
        if "insufficient_quota" in str(error):
            return KeyProblem("Your OpenAI account has no credit left. Add credit at platform.openai.com, then try again.")
        return Offline("OpenAI is busy right now (rate limit). Wait a few seconds and try again.")
    if isinstance(error, (openai.APIConnectionError, openai.APITimeoutError)):
        return Offline("Can't reach OpenAI. Check your internet connection and try again.")
    return error


def ask(system: str, user: str) -> str:
    started = time.perf_counter()
    try:
        reply = get_llm().invoke([SystemMessage(system), HumanMessage(user)])
    except openai.OpenAIError as error:
        raise translate(error) from None
    usage = getattr(reply, "usage_metadata", None) or {}
    meter.record(time.perf_counter() - started, int(usage.get("input_tokens", 0)), int(usage.get("output_tokens", 0)))
    return str(reply.text).strip()


def ask_json(system: str, user: str, shape: type[BaseModel], tries: int = 2):
    rule = "\nReply with only a JSON object with the fields: " + ", ".join(shape.model_fields) + "."
    for _ in range(tries):
        found = re.search(r"\{.*\}", ask(system + rule, user), re.DOTALL)
        try:
            return shape.model_validate(json.loads(found.group(0)))
        except (AttributeError, json.JSONDecodeError, ValidationError):
            continue
    raise BadReply(f"No valid {shape.__name__} in the model's answers")


def test_key(api_key: str, model: str) -> tuple[bool, str]:
    """One tiny request (a few output tokens) to check the key, the model and the credit."""
    client = openai.OpenAI(api_key=api_key, timeout=20, max_retries=0)
    try:
        client.chat.completions.create(model=model, max_completion_tokens=16,
                                       messages=[{"role": "user", "content": "Reply with OK"}])
        return True, f"Key works with {model}."
    except openai.OpenAIError as error:
        problem = translate(error)
        if isinstance(problem, (KeyProblem, Offline)):
            return False, str(problem)
        return False, "OpenAI returned an error. Check the key and model, then try again."
