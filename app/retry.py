import random
import time
from collections.abc import Callable
from typing import TypeVar

import httpx
import requests

T = TypeVar("T")


def transient(exc: Exception) -> bool:
    response = getattr(exc, "response", None)
    code = getattr(response, "status_code", 0)
    return (
        code == 429
        or 500 <= code < 600
        or isinstance(
            exc,
            (
                TimeoutError,
                httpx.TransportError,
                requests.Timeout,
                requests.ConnectionError,
            ),
        )
    )


def retry_delay(exc: Exception, attempt: int) -> float:
    delay = 0.2 * 2**attempt + random.uniform(0, 0.1)
    response = getattr(exc, "response", None)
    if getattr(response, "status_code", None) != 429:
        return delay
    # Respect server-provided seconds, including Google's RetryInfo duration.
    hint = response.headers.get("Retry-After")
    if not hint:
        try:
            details = response.json()["error"]["details"]
            hint = next(
                (item["retryDelay"] for item in details if "retryDelay" in item), None
            )
        except (ValueError, KeyError, TypeError):
            hint = None
    try:
        seconds = float(str(hint).removesuffix("s"))
    except ValueError:
        return delay
    return max(delay, seconds)


def retry_with_backoff(operation: Callable[[], T], retries: int = 3) -> T:
    # Only repeat transport failures. Validation has its own retry budget.
    attempt = 0
    while True:
        try:
            return operation()
        except Exception as exc:
            if attempt >= retries or not transient(exc):
                raise
            delay = retry_delay(exc, attempt)
            if delay > 120:
                raise
            time.sleep(delay)
            attempt += 1
