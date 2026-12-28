import json
from pathlib import Path

import httpx
import pytest
from sqlalchemy import select

from app.db import database
from app.llm.base import Stats
from app.llm.mock_client import MockClient
from app.llm.openai_client import OpenAIClient
from app.models import LLMCall
from app.pipeline.runner import run


def calls() -> list[LLMCall]:
    with database()() as db:
        return list(db.scalars(select(LLMCall).order_by(LLMCall.id)))


def test_attempts_redact_transcripts_and_exceptions(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, tmp_path: Path
) -> None:
    monkeypatch.setattr("app.retry.time.sleep", lambda _: None)
    caplog.set_level("DEBUG")
    client = MockClient(
        [
            TimeoutError("hidden_marker"),
            "visible_marker invalid",
            "hidden_marker invalid",
        ]
    )
    text = "Nori: I will send visible_marker\nObserver: I will send hidden_marker"
    run("v2_optimised", "m", "r", text, ["Nori"], client=client)
    assert "hidden_marker" not in str(client.prompts)
    rows = calls()
    assert [r.retries for r in rows] == [0, 1, 2]
    assert [r.status for r in rows] == ["error", "invalid", "invalid"]
    assert [r.stage for r in rows] == ["extract", "extract", "repair"]
    assert [r.fallback_used for r in rows] == [False, False, True]
    assert rows[0].error_type == "TimeoutError"
    assert len({r.invocation for r in rows}) == 1
    assert all(r.latency_ms >= 0 and r.cost is None for r in rows)
    logs = caplog.text.encode() + (tmp_path / "calls.db").read_bytes()
    for marker in (b"hidden_marker", b"visible_marker", b"Nori", b"Observer"):
        assert marker not in logs
    run("v2_optimised", "m", "r", text, [], client=client)
    assert len(calls()) == 3


def test_usage_across_repair(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("LLM_MODEL_FAST", "fixture")
    monkeypatch.setenv("OPENAI_API_KEY", "fixture")
    prices = tmp_path / "prices.json"
    prices.write_text(json.dumps({"openai": {"fixture": {"input": 2, "output": 4}}}))
    monkeypatch.setattr("app.observability.llm_log.PRICING", prices)
    answers = iter(["invalid", '{"points":[]}', '{"points":[]}'])

    def post(url: str, **kwargs) -> httpx.Response:
        return httpx.Response(
            200,
            request=httpx.Request("POST", url),
            json={
                "choices": [{"message": {"content": next(answers)}}],
                "usage": {
                    "prompt_tokens": 10,
                    "completion_tokens": 5,
                    "total_tokens": 15,
                },
            },
        )

    monkeypatch.setattr(httpx, "post", post)
    stats = Stats()
    args = ("v1_prompt", "m", "r", "Ira: Morning", ["Ira"])
    run(*args, client=OpenAIClient(), stats=stats)
    assert stats.tokens == 30 and stats.cost == pytest.approx(0.00008)
    prices.write_text("{}")
    run(*args, client=OpenAIClient())
    rows = calls()
    assert [r.status for r in rows] == ["invalid", "ok", "ok"]
    assert [r.retries for r in rows] == [0, 1, 0]
    assert rows[-1].cost is None
    assert rows[0].cost == pytest.approx(0.00004)
    assert all(
        (r.input_tokens, r.output_tokens, r.total_tokens) == (10, 5, 15)
        and not r.fallback_used
        for r in rows
    )
