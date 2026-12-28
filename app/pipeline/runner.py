import os
from datetime import date

import httpx

from app.consent.filter import opted_in
from app.llm.anthropic_client import AnthropicClient
from app.llm.base import LLMClient, Stats
from app.llm.gemini_client import GeminiClient
from app.llm.mock_client import MockClient
from app.llm.openai_client import OpenAIClient
from app.observability.llm_log import CallLog
from app.parsing.readers import read
from app.pipeline import extractor_v1, rules_extractor
from app.pipeline.verifier import verify
from app.schemas import Point

VERSIONS = ("v0_rules", "v1_prompt", "v2_optimised")
PROVIDERS = {
    "mock": MockClient,
    "anthropic": AnthropicClient,
    "openai": OpenAIClient,
    "gemini": GeminiClient,
}


def run(
    version: str,
    meeting_id: str,
    run_id: str,
    transcript: str,
    names: list[str],
    *,
    meeting_date: date | None = None,
    client: LLMClient | None = None,
    stats: Stats | None = None,
    filename: str = "paste.txt",
) -> list[Point]:
    if version not in VERSIONS:
        raise ValueError("Unknown version")
    turns = opted_in(read(transcript.encode(), filename), names)
    if not turns:
        return []
    if version == "v0_rules":
        return rules_extractor.extract(meeting_id, run_id, turns)
    stats = stats or Stats()
    client = client or PROVIDERS[os.getenv("LLM_PROVIDER", "mock")]()
    log = CallLog(client, run_id, version, stats)
    try:
        return extractor_v1.extract(
            turns, meeting_id, run_id, version, meeting_date, log, stats
        )
    except (
        httpx.HTTPError,
        TimeoutError,
        ValueError,
        LookupError,
        TypeError,
        StopIteration,
    ):
        # Never include raw provider payloads in a fallback message.
        stats.fallback = True
        points = rules_extractor.extract(meeting_id, run_id, turns)
        for point in points:
            verify(point, {t.speaker for t in turns})
        return points
    finally:
        log.save()
