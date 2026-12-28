import os

import httpx

from app.llm.base import Extraction, Reply


class OpenAIClient:
    endpoint = "https://api.openai.com/v1/chat/completions"
    key_variable = "OPENAI_API_KEY"

    timeout: float | httpx.Timeout = 30

    def complete(self, system: str, data: str) -> Reply:
        payload = {
            "model": os.environ["LLM_MODEL_FAST"],
            "temperature": 0,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": data},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": "minutes",
                    "strict": True,
                    "schema": Extraction.model_json_schema(),
                },
            },
        }
        response = httpx.post(
            self.endpoint,
            json=payload,
            headers={"Authorization": "Bearer " + os.environ[self.key_variable]},
            timeout=self.timeout,
        )
        response.raise_for_status()
        body = response.json()
        usage = body.get("usage") or {}
        return Reply(
            body["choices"][0]["message"]["content"],
            usage.get("total_tokens"),
            usage.get("prompt_tokens"),
            usage.get("completion_tokens"),
            http_status=response.status_code,
        )
