import json
import os

import httpx

from app.llm.base import Extraction, Reply


class AnthropicClient:
    def complete(self, system: str, data: str) -> Reply:
        # A forced structured response has no executable side effects.
        payload = {
            "model": os.environ["LLM_MODEL_FAST"],
            "max_tokens": 4096,
            "temperature": 0,
            "system": system,
            "messages": [{"role": "user", "content": data}],
            "tools": [
                {
                    "name": "minutes",
                    "description": "Return extracted points",
                    "input_schema": Extraction.model_json_schema(),
                }
            ],
            "tool_choice": {"type": "tool", "name": "minutes"},
        }
        response = httpx.post(
            "https://api.anthropic.com/v1/messages",
            json=payload,
            headers={
                "x-api-key": os.environ["ANTHROPIC_API_KEY"],
                "anthropic-version": "2023-06-01",
            },
            timeout=30,
        )
        response.raise_for_status()
        body = response.json()
        usage = body.get("usage") or {}
        tokens = usage["input_tokens"] + usage["output_tokens"] if usage else None

        block = next(
            b
            for b in body["content"]
            if b["type"] == "tool_use" and b["name"] == "minutes"
        )
        return Reply(
            json.dumps(block["input"]),
            tokens,
            usage.get("input_tokens"),
            usage.get("output_tokens"),
            http_status=response.status_code,
        )
