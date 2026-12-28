"""Google's OpenAI-compatible chat endpoint. One client per sequential eval run."""

import os
import time

from app.llm.openai_client import OpenAIClient


class GeminiClient(OpenAIClient):
    endpoint = (
        "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
    )
    key_variable = "GEMINI_API_KEY"

    def __init__(self) -> None:
        rpm = int(os.getenv("GEMINI_RPM", "0"))
        if rpm < 0:
            raise ValueError("GEMINI_RPM cannot be negative")
        self.interval = 60 / rpm if rpm else 0
        self.next_start = 0.0

    def pace(self) -> None:
        # Space request starts, including retries. Do not count waiting as API latency.
        remaining = self.next_start - time.monotonic()
        if remaining > 0:
            time.sleep(remaining)
        self.next_start = time.monotonic() + self.interval
