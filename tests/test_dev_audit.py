import re
from difflib import SequenceMatcher

import httpx
import pytest

from app.llm.gemini_client import GeminiClient
from app.pipeline.factuality import assess
from app.pipeline.prompts import EXAMPLES
from evals.run_eval import evaluate, load_cases, summary


def test_new_examples_are_distinct() -> None:
    lines = [
        line.partition(": ")[2].casefold()
        for c in load_cases("dev", False)
        for line in c.transcript.splitlines()
    ]
    examples = re.findall("'([^']+)'", EXAMPLES)
    assert len(examples) == 3
    for example in examples:
        for line in lines:
            assert example.casefold() not in line
            assert SequenceMatcher(None, example.casefold(), line).ratio() < 0.75


@pytest.mark.parametrize(
    "rewrite", ["Ira will send 3 boxes by Friday.", "Ira will send 3 boxes by Friday!"]
)
def test_speaker(rewrite: str) -> None:
    label = assess("I'll send 3 boxes by Friday.", rewrite, "Ira")
    assert not label.unsupported and not label.omitted


@pytest.mark.parametrize(
    "rewrite",
    [
        "Ali will send 3 boxes by Friday.",
        "Ira will send 30 boxes by Friday.",
        "Ira will send 3 boxes by Saturday.",
        "Ira will send 3 boxes by Friday to Rome.",
        "Ira will sell 3 boxes by Friday.",
    ],
)
def test_facts(rewrite: str) -> None:
    assert assess("I will send 3 boxes by Friday.", rewrite, "Ira").unsupported


def test_missing_details() -> None:
    label = assess(
        "I will not send 3 boxes by 2030-04-02 unless approved.",
        "Ira will send boxes.",
        "Ira",
    )
    assert set(label.omitted) == {"negation", "numbers", "conditions", "dates"}
    assert label.unsupported
    assert assess(
        "I will send files tomorrow", "Ira will send files", "Ira"
    ).omitted == ("dates",)
    assert (
        assess(
            "If ready, I will send files", "If ready, Ira will send files", "Ira"
        ).omitted
        == ()
    )
    assert assess(
        "I will send files if ready", "Ira will send files if approved", "Ira"
    ).unsupported
    assert assess("I will pay Ali", "Ali will pay Ira", "Ira").unsupported
    assert assess(
        "I will send 2 pens and 4 pads", "Ira will send 4 pens and 2 pads", "Ira"
    ).unsupported


def test_usage_after_failures(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_MODEL_FAST", "gemini-3.1-flash-lite")
    monkeypatch.setenv("GEMINI_API_KEY", "fixture")
    monkeypatch.setenv("GEMINI_TIER", "free")
    monkeypatch.setenv("GEMINI_RPM", "0")
    monkeypatch.setenv("GEMINI_READ_TIMEOUT", "90")
    monkeypatch.setattr("app.retry.time.sleep", lambda _: None)
    statuses = iter([503, 0, 200])

    def post(url: str, **kwargs) -> httpx.Response:
        assert kwargs["timeout"].read == 90
        status = next(statuses)
        if not status:
            raise httpx.ReadTimeout("redacted")
        return httpx.Response(
            status,
            request=httpx.Request("POST", url),
            json={
                "choices": [{"message": {"content": '{"points":[]}'}}],
                "usage": {
                    "prompt_tokens": 20,
                    "completion_tokens": 3,
                    "total_tokens": 23,
                },
            },
        )

    monkeypatch.setattr(httpx, "post", post)
    row = evaluate(load_cases("dev", False)[0], "v1_prompt", "fixture", GeminiClient())
    usage = summary([row], "v1_prompt", "gemini")["usage"]
    assert usage["http_status_codes"] == {503: 1, 200: 1}
    assert usage["timeouts"] == {"ReadTimeout": 1}
    assert usage["failed_attempts"] == 2 and usage["known_tokens"] == 23
    assert not usage["tokens_complete"] and not usage["cost_complete"]
    assert usage["total_tokens"] is usage["total_cost"] is None
    assert usage["known_cost"] == 0
