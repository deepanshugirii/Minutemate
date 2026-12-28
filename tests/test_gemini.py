import json
import sys
from pathlib import Path

import httpx
import pytest
from sqlalchemy import select

from app.db import database
from app.llm.base import Stats
from app.llm.gemini_client import GeminiClient
from app.models import LLMCall
from app.pipeline.runner import run
from evals import run_eval


@pytest.fixture(autouse=True)
def gemini_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "fixture")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("LLM_MODEL_FAST", "gemini-3.1-flash-lite")
    monkeypatch.setenv("GEMINI_TIER", "free")
    monkeypatch.setenv("GEMINI_RPM", "0")


def success(url: str) -> httpx.Response:
    return httpx.Response(
        200,
        request=httpx.Request("POST", url),
        json={
            "choices": [{"message": {"content": '{"points":[]}'}}],
            "usage": {
                "prompt_tokens": 100,
                "completion_tokens": 50,
                "total_tokens": 150,
            },
        },
    )


def calls() -> list[LLMCall]:
    with database()() as session:
        return list(session.scalars(select(LLMCall).order_by(LLMCall.id)))


@pytest.mark.parametrize("version", ["v1_prompt", "v2_optimised"])
def test_dev_command(
    version: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def post(url: str, **kwargs) -> httpx.Response:
        assert (
            url
            == "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
        )
        assert kwargs["headers"]["Authorization"] == "Bearer fixture"
        assert kwargs["json"]["model"] == "gemini-3.1-flash-lite"
        assert kwargs["json"]["response_format"]["type"] == "json_schema"
        assert "private_marker" not in str(kwargs["json"])
        return success(url)

    monkeypatch.setattr(httpx, "post", post)
    dev = Path("evals/cases/dev.jsonl").read_text().splitlines()[0]
    fixture = json.loads(dev)
    fixture["transcript"] += "\nObserver: private_marker"
    monkeypatch.chdir(tmp_path)
    Path("evals/cases").mkdir(parents=True)
    Path("evals/cases/dev.jsonl").write_text(json.dumps(fixture))
    monkeypatch.setattr(run_eval.subprocess, "check_output", lambda *a, **kw: "fixture")
    monkeypatch.setattr(
        sys, "argv", ["run_eval", "--split", "dev", "--version", version]
    )
    run_eval.main()
    result = json.loads(next(Path("evals/results").glob("*.json")).read_text())
    assert not result["reportable"]
    assert result["config"]["provider"] == "gemini"
    assert result["metrics"]["source_counts"]["model"] == 1
    assert result["metrics"]["tokens_per_meeting"] == 150
    assert result["metrics"]["cost_per_meeting"] == 0
    (row,) = calls()
    assert row.provider == "gemini" and row.model == "gemini-3.1-flash-lite"
    assert (row.input_tokens, row.output_tokens, row.total_tokens, row.cost) == (
        100,
        50,
        150,
        0,
    )


@pytest.mark.parametrize("tier,expected", [("paid", 0.0001), ("unknown", None)])
def test_price(
    monkeypatch: pytest.MonkeyPatch, tier: str, expected: float | None
) -> None:
    monkeypatch.setenv("GEMINI_TIER", tier)
    monkeypatch.setattr(httpx, "post", lambda url, **kwargs: success(url))
    stats = Stats()
    run("v1_prompt", "m", "r", "Ira: Hi", ["Ira"], stats=stats)
    assert stats.cost == expected


@pytest.mark.parametrize("header", [True, False])
def test_limit_then_recovery(header: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    waits = []
    monkeypatch.setattr("app.retry.time.sleep", waits.append)

    def post(url: str, **kwargs) -> httpx.Response:
        if waits:
            return success(url)
        return httpx.Response(
            429,
            request=httpx.Request("POST", url),
            headers={"Retry-After": "7"} if header else {},
            json={"error": {"details": [{"retryDelay": "3.5s"}]}},
        )

    monkeypatch.setattr(httpx, "post", post)
    run("v1_prompt", "m", "r", "Ira: Hi", ["Ira"])
    assert waits == [7 if header else 3.5]
    first, last = calls()
    assert first.error_type == "HTTP429" and first.cost is None
    assert last.retries == 1 and last.status == "ok" and not last.fallback_used


def test_exhausted(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.retry.time.sleep", lambda _: None)
    monkeypatch.setattr(
        httpx,
        "post",
        lambda url, **kw: httpx.Response(429, request=httpx.Request("POST", url)),
    )
    stats = Stats()
    points = run(
        "v2_optimised",
        "m",
        "r",
        "Ira: I will prepare the pricing sheet.",
        ["Ira"],
        stats=stats,
    )
    assert stats.fallback and len(calls()) == 4
    assert calls()[-1].fallback_used and points[0].version == "v0_rules"


def test_pacing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_RPM", "5")
    waits = []
    monkeypatch.setattr("app.llm.gemini_client.time.sleep", waits.append)
    monkeypatch.setattr("app.llm.gemini_client.time.monotonic", lambda: 100)
    client = GeminiClient()
    client.pace()
    client.pace()
    assert waits == [12]


def test_key_required(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY")
    monkeypatch.setattr(
        sys, "argv", ["run_eval", "--split", "dev", "--version", "v1_prompt"]
    )
    with pytest.raises(SystemExit):
        run_eval.main()
