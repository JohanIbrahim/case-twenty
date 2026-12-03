import httpx
import openai
import pytest
from langchain_core.messages import AIMessage

from twenty import llm, report, rules
from twenty.meter import meter


class StubChat:
    """Stands in for ChatOpenAI: replies with JSON and reports token usage like the real one."""

    def __init__(self, content=None):
        self.content = content

    def invoke(self, messages):
        asks_for_hint = "hint" in messages[0].content.lower().split("fields:")[-1]
        content = self.content or ('{"hint": "It is often found close to people."}' if asks_for_hint
                                   else '{"answer": "yes"}')
        return AIMessage(content=content, usage_metadata={"input_tokens": 120, "output_tokens": 6,
                                                               "total_tokens": 126})


def test_every_model_call_is_timed_and_counted(monkeypatch):
    monkeypatch.setattr(llm, "get_llm", lambda: StubChat())
    before = len(meter.calls)
    assert llm.ask("system", "Is it alive?") == '{"answer": "yes"}'
    call = meter.calls[-1]
    assert len(meter.calls) == before + 1 and call.input_tokens == 120 and call.output_tokens == 6


def test_unreadable_reply_is_retried_once_then_reported(monkeypatch):
    monkeypatch.setattr(llm, "get_llm", lambda: StubChat("I think so!"))
    before = len(meter.calls)
    with pytest.raises(llm.BadReply):
        llm.ask_json("system", "Is it alive?", __import__("twenty.models", fromlist=["Reply"]).Reply)
    assert len(meter.calls) == before + 2


def test_openai_errors_become_player_messages():
    request = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
    auth = openai.AuthenticationError("bad key", response=httpx.Response(401, request=request), body=None)
    quota = openai.RateLimitError("insufficient_quota", response=httpx.Response(429, request=request), body=None)
    assert isinstance(llm.translate(auth), llm.KeyProblem)
    assert "no credit" in str(llm.translate(quota))
    assert isinstance(llm.translate(openai.APIConnectionError(request=request)), llm.Offline)


def test_report_script_plays_the_fixed_script_and_writes_both_files(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test.key.for.tests.only")
    monkeypatch.setenv("OPENAI_PRICE_INPUT_PER_M", "0.15")
    monkeypatch.setenv("OPENAI_PRICE_OUTPUT_PER_M", "0.60")
    monkeypatch.setattr(llm, "get_llm", lambda: StubChat())
    monkeypatch.setattr(report, "ROOT", tmp_path)
    report.main(["--runs", "2", "--yes"])
    files = sorted(p.name for p in (tmp_path / "reports").iterdir())
    assert len(files) == 2 and files[0].endswith(".csv") and files[1].endswith(".md")
    text = (tmp_path / "reports" / files[1]).read_text()
    assert "Games played: 2 (2 won)" in text and "$0.0" in text
    assert "Model calls: 19.0" in text                    # 18 questions + 1 hint; the final guess is free
    assert len(report.script("cat")) == rules.MAX_QUESTIONS
