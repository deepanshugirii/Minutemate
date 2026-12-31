"""Synchronous Recall boundary. The caller supplies and owns the transport."""

import asyncio
import logging
import time
from collections.abc import Callable
from concurrent.futures import CancelledError
from contextvars import ContextVar
from uuid import UUID

import httpx

from .config import RecallConfig
from .errors import Failure, RecallError
from .models import Bot, build_bot_request

_INTERRUPTS = (
    KeyboardInterrupt,
    SystemExit,
    asyncio.CancelledError,
    CancelledError,
    GeneratorExit,
)
_BASE = "https://ap-northeast-1.recall.ai/api/v1/bot/"
_log = logging.getLogger(__name__)
_in_exchange = ContextVar("recall_http_exchange", default=False)


def _allow_http_log(record: logging.LogRecord) -> bool:
    return not _in_exchange.get()


def _protect_transport_logs() -> None:
    # Logger filters do not propagate to children. Install one persistent,
    # context-local filter on each emitter, including HTTP/2 header codecs.
    for name in (
        "httpx",
        "httpcore",
        "httpcore.connection",
        "httpcore.http11",
        "httpcore.http2",
        "httpcore.proxy",
        "httpcore.socks",
        "hpack.hpack",
        "hpack.table",
    ):
        logging.getLogger(name).addFilter(_allow_http_log)


def _failure(code: int, targeted: bool) -> Failure:
    if code == 404 and targeted:
        return Failure.UNKNOWN
    if 500 <= code < 600:
        return Failure.UNAVAILABLE
    return {
        400: Failure.INVALID,
        401: Failure.AUTH,
        402: Failure.CREDIT,
        403: Failure.DENIED,
        405: Failure.INVALID,
        408: Failure.TIMEOUT,
        409: Failure.CONFLICT,
        429: Failure.LIMITED,
    }.get(code, Failure.UNEXPECTED)


class RecallClient:
    def __init__(
        self,
        config: RecallConfig,
        transport: httpx.BaseTransport,
        *,
        sleep: Callable[[float], None] = time.sleep,
    ):
        config.validate()
        if not isinstance(transport, httpx.BaseTransport):
            raise RecallError(Failure.CONFIG)
        _protect_transport_logs()
        self._config = config
        self._transport = transport
        self._sleep = sleep

    def create_bot(self, meeting_url: str, *, operation_id: UUID) -> Bot:
        if not isinstance(operation_id, UUID) or not operation_id.int:
            raise RecallError(Failure.INVALID)
        request = build_bot_request(self._config, meeting_url)
        return self._bot(
            "POST", operation_id=operation_id, body=request.body.get_secret_value()
        )

    def retrieve_bot(self, bot_id: UUID) -> Bot:
        return self._bot("GET", bot_id)

    def leave_call(self, bot_id: UUID) -> Bot:
        return self._bot("POST", bot_id)

    def cancel_scheduled_bot(self, bot_id: UUID) -> None:
        self._send("DELETE", bot_id)

    def _bot(
        self,
        method: str,
        bot_id: UUID | None = None,
        *,
        operation_id: UUID | None = None,
        body: bytes = b"",
    ) -> Bot:
        raw = self._send(method, bot_id, operation_id, body)
        try:
            return Bot.parse(raw, bot_id)
        except CancelledError:
            raise
        except Exception:  # noqa: BLE001 - parser errors can include provider data
            _log.debug("Recall %s response rejected", method)
        # Raise outside the handler so provider data is absent from exception chains.
        raise RecallError(
            Failure.UNEXPECTED, uncertain_creation=operation_id is not None
        )

    def _send(
        self,
        method: str,
        bot_id: UUID | None,
        operation_id: UUID | None = None,
        body: bytes = b"",
    ) -> bytes:
        creating = operation_id is not None
        headers = {"Authorization": "Token " + self._config.api_key.get_secret_value()}
        if creating:
            url = _BASE
            headers.update(
                {
                    "Idempotency-Key": str(operation_id),
                    "Content-Type": "application/json",
                }
            )
            expected = 201
        else:
            if not isinstance(bot_id, UUID) or not bot_id.int:
                raise RecallError(Failure.INVALID)
            url = _BASE + str(bot_id) + ("/leave_call/" if method == "POST" else "/")
            expected = 204 if method == "DELETE" else 200

        request = httpx.Request(
            method,
            url,
            headers=headers,
            content=body,
            extensions={"timeout": httpx.Timeout(15, connect=5).as_dict()},
        )
        # Only GETs can reach a second attempt. Never wait less than Recall asks.
        for attempt in range(3):
            token = _in_exchange.set(True)
            try:
                result = self._exchange(request, expected, creating)
            finally:
                _in_exchange.reset(token)
            if isinstance(result, bytes):
                return result
            _log.debug(
                "Recall %s attempt %d failed (%s)",
                method,
                attempt + 1,
                result.reason.value,
            )
            if (
                method != "GET"
                or result.retry_blocked
                or attempt == 2
                or result.reason
                not in (Failure.TIMEOUT, Failure.LIMITED, Failure.UNAVAILABLE)
                or (result.retry_after is not None and result.retry_after > 5)
                or (result.reason == Failure.LIMITED and result.retry_after is None)
            ):
                raise result
            self._sleep(max(0.5 * 2**attempt, result.retry_after or 0))
        raise AssertionError("unreachable")

    def _exchange(
        self, request: httpx.Request, expected: int, creating: bool
    ) -> bytes | RecallError:
        # Direct transport calls skip redirect, proxy, cookie and logging middleware.
        try:
            response = self._transport.handle_request(request)
        except _INTERRUPTS:
            raise
        except Exception as exc:  # noqa: BLE001 - untrusted transport boundary
            return _transport_error(exc, creating)

        # Finish handling the primary exception before close, so Python cannot
        # attach a sensitive read failure to a cleanup interruption as context.
        # Interruptions outrank ordinary failures. Within each class, first wins.
        interrupt = None
        try:
            result = _read_response(response, expected, creating)
        except _INTERRUPTS as exc:
            interrupt = exc
        except Exception as exc:  # noqa: BLE001 - untrusted response
            result = _transport_error(exc, creating)

        try:
            response.close()
        except _INTERRUPTS:
            if interrupt is None:
                raise
        except Exception as exc:  # noqa: BLE001 - untrusted cleanup
            if interrupt is None and isinstance(result, bytes):
                result = _transport_error(exc, creating)

        if interrupt is not None:
            raise interrupt
        return result


def _transport_error(exc: Exception, creating: bool) -> RecallError:
    if isinstance(exc, (httpx.TimeoutException, TimeoutError)):
        reason = Failure.TIMEOUT
    elif isinstance(exc, (httpx.TransportError, OSError)):
        reason = Failure.UNAVAILABLE
    else:
        reason = Failure.UNEXPECTED
    return RecallError(reason, uncertain_creation=creating)


def _read_response(
    response: httpx.Response, expected: int, creating: bool
) -> bytes | RecallError:
    code = response.status_code
    if code == expected:
        return response.read()
    reason = _failure(code, not creating)
    hint = response.headers.get("Retry-After")
    retry_after = None
    if hint is not None and hint.isascii() and hint.isdigit() and len(hint) <= 9:
        retry_after = int(hint)
    elif code == 507 and hint is None:
        retry_after = 30
    elif hint is not None and reason in (
        Failure.UNAVAILABLE,
        Failure.TIMEOUT,
    ):
        # Unknown delay format. Surface the error without retrying.
        return RecallError(reason, uncertain_creation=creating, retry_blocked=True)
    return RecallError(
        reason,
        retry_after=retry_after,
        uncertain_creation=creating
        and (code < 400 or code >= 500 or code in (408, 409)),
    )
