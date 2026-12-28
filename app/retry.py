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


def retry_with_backoff(operation: Callable[[], T], retries: int = 3) -> T:
    # Only repeat transport failures. Validation has its own retry budget.
    attempt = 0
    while True:
        try:
            return operation()
        except Exception as exc:
            if attempt >= retries or not transient(exc):
                raise
            time.sleep(0.2 * 2**attempt + random.uniform(0, 0.1))
            attempt += 1
