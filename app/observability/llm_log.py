"""Trace each physical provider attempt, including failed attempts and repairs."""

import json
import math
import os
from contextvars import ContextVar
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from time import perf_counter_ns
from uuid import uuid4

import httpx
from sqlalchemy.orm import Session, sessionmaker

from app.db import database
from app.llm.anthropic_client import AnthropicClient
from app.llm.base import LLMClient, Reply, Stats
from app.llm.gemini_client import GeminiClient
from app.llm.mock_client import MockClient
from app.llm.openai_client import OpenAIClient
from app.models import LLMCall

PRICING = Path(__file__).resolve().parents[2] / "config" / "pricing.json"


def price(call: LLMCall) -> float | None:
    # Rates are USD per million tokens. Missing usage or prices stay unknown.
    if call.input_tokens is None or call.output_tokens is None:
        return None
    try:
        rates = json.loads(PRICING.read_text())[call.provider][call.model]
        if call.provider == "gemini":
            rates = rates[os.getenv("GEMINI_TIER", "unknown")]
        for rate in (rates["input"], rates["output"]):
            if type(rate) not in (int, float) or rate < 0 or not math.isfinite(rate):
                return None
        return (
            call.input_tokens * rates["input"] + call.output_tokens * rates["output"]
        ) / 1_000_000
    except (OSError, ValueError, TypeError, KeyError):
        return None


@lru_cache(maxsize=4)
def sessions(url: str) -> sessionmaker[Session]:
    return database(url)


# Offline concurrent simulations must never inherit the operator's log destination.
log_destination: ContextVar[sessionmaker[Session] | None] = ContextVar(
    "log_destination", default=None
)


class CallLog:
    def __init__(self, client: LLMClient, run_id: str, version: str, stats: Stats):
        self.client = client
        self.provider = {
            OpenAIClient: "openai",
            GeminiClient: "gemini",
            AnthropicClient: "anthropic",
            MockClient: "mock",
        }.get(type(client), "custom")
        self.run_id = run_id
        self.version = version
        self.stats = stats
        self.invocation = uuid4().hex
        self.rows: list[LLMCall] = []

    def request(self, system: str, data: str, stage: str) -> Reply:
        model = (
            os.getenv("LLM_MODEL_FAST")
            if self.provider in ("openai", "anthropic", "gemini")
            else None
        )
        if isinstance(self.client, GeminiClient):
            self.client.pace()
        row = LLMCall(
            timestamp=datetime.now(UTC).replace(tzinfo=None),
            run_id=self.run_id,
            invocation=self.invocation,
            stage=stage,
            provider=self.provider,
            model=model,
            version=self.version,
            retries=len(self.rows),
            status="error",
            fallback_used=False,
        )
        self.rows.append(row)
        self.stats.calls += 1
        start = perf_counter_ns()
        try:
            reply = self.client.complete(system, data)
        except Exception as exc:
            code = getattr(getattr(exc, "response", None), "status_code", None)
            row.error_type = f"HTTP{code}" if code else type(exc).__name__
            if code:
                self.stats.http_codes[code] += 1
            if isinstance(exc, (httpx.TimeoutException, TimeoutError)):
                self.stats.timeouts[type(exc).__name__] += 1
            raise
        finally:
            row.latency_ms = (perf_counter_ns() - start) / 1e6
        if reply.http_status:
            self.stats.http_codes[reply.http_status] += 1
        row.status = "ok"
        row.input_tokens = reply.input_tokens
        row.output_tokens = reply.output_tokens
        row.total_tokens = reply.tokens
        row.cost = price(row)
        return reply

    def save(self) -> None:
        # The last attempt alone triggers fallback. Persist outside the review transaction.
        if not self.rows:
            return
        last = self.rows[-1]
        if self.stats.fallback:
            last.fallback_used = True
            if last.status == "ok":
                last.status = "error"
        stats = self.stats
        stats.failed_attempts = sum(r.status != "ok" for r in self.rows)
        tokens = [r.total_tokens for r in self.rows if r.total_tokens is not None]
        costs = [r.cost for r in self.rows if r.cost is not None]
        stats.known_tokens = sum(tokens)
        stats.known_cost = sum(costs)
        stats.priced_calls = len(costs)
        stats.metered_calls = len(tokens)
        stats.tokens = sum(tokens) if len(tokens) == len(self.rows) else None
        stats.cost = sum(costs) if len(costs) == len(self.rows) else None
        factory = log_destination.get() or sessions(
            os.getenv("DATABASE_URL", "sqlite:///minutemate.db")
        )
        with factory.begin() as db:
            db.add_all(self.rows)
