"""No real credentials, environment lookup, sockets or provider fixtures."""

import asyncio
import json
import logging
import socket
from concurrent.futures import CancelledError
from dataclasses import replace
from uuid import UUID

import httpx
import pytest

from app.integrations.recall.client import RecallClient
from app.integrations.recall.config import RecallConfig
from app.integrations.recall.doctor import diagnose
from app.integrations.recall.errors import Failure, RecallError
from app.integrations.recall.meeting_url import validate_meeting_url
from app.integrations.recall.models import build_bot_request

ORIGINAL_HANDLE_REQUEST = httpx.HTTPTransport.handle_request
KEY = "synthetic-key-canary"
SECRET = "whsec_Y2FuYXJ5"
PASS = "PassCanary%2Bxab=="
ZOOM = "https://us02web.zoom.us/j/123456789?pwd=" + PASS
MEET = "https://meet.google.com/abc-defg-hij"
BASE = "https://ap-northeast-1.recall.ai/api/v1/bot/"
BOT = UUID(int=1)
OP = UUID(int=2)
SUCCESS = {"id": str(BOT), "status_changes": [{"code": "in_call_recording"}]}
ENV = {
    "RECALL_ENABLED": "true",
    "RECALL_API_KEY": KEY,
    "RECALL_WORKSPACE_VERIFICATION_SECRET": SECRET,
    "RECALL_PUBLIC_BASE_URL": "https://hooks.example.org/",
}
CONFIG = RecallConfig.from_env(ENV)


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("network attempted")

    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", forbidden)


def test_disabled():
    cfg = RecallConfig.from_env({})
    assert "Enabled: no" in diagnose(cfg)
    assert "API key: missing" in diagnose(cfg)
    with pytest.raises(RecallError) as error:
        RecallClient(cfg, httpx.MockTransport(lambda r: pytest.fail()))
    assert error.value.reason is Failure.DISABLED


@pytest.mark.parametrize(
    "field,value",
    [
        ("ENABLED", "perhaps"),
        ("REGION", "malicious.example"),
        ("TRANSCRIPTION_LANGUAGE", "fr"),
        ("TRANSCRIPTION_MODE", "prioritize_accuracy"),
        ("BOT_NAME", " "),
        ("API_KEY", ""),
        ("API_KEY", SECRET),
        ("API_KEY", "bad\nheader"),
        ("WORKSPACE_VERIFICATION_SECRET", ""),
        ("WORKSPACE_VERIFICATION_SECRET", KEY),
        ("WORKSPACE_VERIFICATION_SECRET", "whsec_!"),
        ("PUBLIC_BASE_URL", ""),
        ("PUBLIC_BASE_URL", "http://example.org"),
        ("PUBLIC_BASE_URL", "https://user:@host.example"),
        ("PUBLIC_BASE_URL", "https://127.0.0.1"),
        ("PUBLIC_BASE_URL", "https://hooks.example/?pwd=" + PASS),
    ],
)
def test_invalid_settings(field, value):
    cfg = RecallConfig.from_env({**ENV, "RECALL_" + field: value})
    with pytest.raises(RecallError) as error:
        build_bot_request(cfg, MEET)
    assert error.value.reason is Failure.CONFIG
    assert Failure.CONFIG.value in diagnose(cfg)
    safe(repr(cfg) + str(error.value) + diagnose(cfg))


def safe(text):
    for canary in (SECRET, KEY, PASS, MEET, ZOOM, "hooks.example", "PassCanary"):
        assert canary not in text


@pytest.mark.parametrize(
    "url",
    [
        MEET,
        ZOOM,
        "https://zoom.us/j/123456789",
        "https://team.zoom.com/j/123456789?pwd=X",
    ],
)
def test_urls(url):
    assert validate_meeting_url(url).get_secret_value() == url
    safe(repr(validate_meeting_url(url)))


@pytest.mark.parametrize(
    "url",
    [
        "",
        " " + MEET,
        MEET + "\n",
        MEET + "?token=x",
        MEET + "#extra",
        MEET[:-1],
        MEET.replace("https", "http"),
        MEET.replace("google", "gοogle"),
        MEET.replace("com", "com.bad.example"),
        MEET.replace("meet.", "user@meet."),
        "https://teams.microsoft.com/x",
        "https://notzoom.us/j/123456789",
        ZOOM.replace("zoom.us", "zoom.us.evil.org"),
        ZOOM.replace("zoom.us", "zoom.us:443"),
        ZOOM.replace("us02web", "user:pass@us02web"),
        ZOOM.replace("123", "1"),
        ZOOM.replace("123", "abc"),
        ZOOM + "&pwd=two",
        ZOOM + "%zz",
        ZOOM + "#secret",
        ZOOM.replace("us02web.", "evil.org\\@"),
        "https://zoom.us/my/user",
    ],
)
def test_reject(url):
    with pytest.raises(RecallError) as error:
        build_bot_request(CONFIG, url)
    assert error.value.reason is Failure.MEETING
    safe(str(error.value))


def test_operations(caplog):
    caplog.set_level(logging.DEBUG)
    requests = []
    responses = []

    def handler(req):
        requests.append(req)
        code = [201, 200, 200, 204][len(requests) - 1]
        response = (
            httpx.Response(code, json={**SUCCESS, "meeting_url": ZOOM})
            if code != 204
            else httpx.Response(code)
        )
        responses.append(response)
        return response

    with httpx.MockTransport(handler) as transport:
        client = RecallClient(CONFIG, transport)
        bot = client.create_bot(ZOOM, operation_id=OP)
        assert bot.id == BOT
        assert client.retrieve_bot(BOT).statuses == ("in_call_recording",)
        assert client.leave_call(BOT) == bot
        assert client.cancel_scheduled_bot(BOT) is None
    assert all(response.is_closed for response in responses)
    target = BASE + str(BOT) + "/"
    assert [(req.method, str(req.url)) for req in requests] == [
        ("POST", BASE),
        ("GET", target),
        ("POST", target + "leave_call/"),
        ("DELETE", target),
    ]
    for req in requests:
        assert req.headers["Authorization"] == "Token " + KEY
        assert req.extensions["timeout"]["connect"] == 5
        assert req.extensions["timeout"]["read"] == 15
        assert SECRET not in str(req.headers.raw)
        assert KEY not in req.content.decode() and SECRET not in req.content.decode()
    assert requests[0].headers["Idempotency-Key"] == str(OP)
    assert json.loads(requests[0].content) == {
        "meeting_url": ZOOM,
        "bot_name": "MinuteMate",
        "recording_config": {
            "retention": None,
            "meeting_metadata": None,
            "video_mixed_mp4": None,
            "participant_events": {},
            "transcript": {
                "provider": {
                    "recallai_streaming": {
                        "mode": "prioritize_low_latency",
                        "language_code": "en",
                    }
                }
            },
            "realtime_endpoints": [
                {
                    "type": "webhook",
                    "url": "https://hooks.example.org/webhooks/recall/realtime",
                    "events": [
                        "participant_events.join",
                        "participant_events.leave",
                        "transcript.data",
                    ],
                }
            ],
        },
    }
    assert "ready locally" in diagnose(CONFIG) and "not tested" in diagnose(CONFIG)
    safe(
        caplog.text
        + diagnose(CONFIG)
        + repr((client, bot, build_bot_request(CONFIG, ZOOM), CONFIG))
    )


@pytest.mark.parametrize(
    "code,reason",
    [
        (400, Failure.INVALID),
        (401, Failure.AUTH),
        (402, Failure.CREDIT),
        (403, Failure.DENIED),
        (405, Failure.INVALID),
        (408, Failure.TIMEOUT),
        (409, Failure.CONFLICT),
        (429, Failure.LIMITED),
        (502, Failure.UNAVAILABLE),
        (507, Failure.UNAVAILABLE),
        (307, Failure.UNEXPECTED),
        (200, Failure.UNEXPECTED),
    ],
)
def test_create_never_replays(code, reason, caplog):
    calls = []

    def handle(req):
        calls.append(req)
        return httpx.Response(
            code,
            headers={"Location": "https://bad.example", "Retry-After": "30"},
            text=KEY + SECRET + ZOOM,
        )

    with pytest.raises(RecallError) as error:
        RecallClient(CONFIG, httpx.MockTransport(handle)).create_bot(
            ZOOM, operation_id=OP
        )
    assert error.value.reason is reason
    assert error.value.uncertain_creation == (code in (408, 409, 502, 507, 307, 200))
    assert len(calls) == 1
    safe(caplog.text + repr(error.value))


@pytest.mark.parametrize(
    "exc", [httpx.ReadTimeout, httpx.ConnectError, httpx.WriteError, RuntimeError]
)
def test_uncertain(exc, caplog):
    calls = []

    def handle(req):
        calls.append(req)
        raise exc(KEY + SECRET + ZOOM)

    client = RecallClient(CONFIG, httpx.MockTransport(handle))
    with pytest.raises(RecallError) as error:
        client.create_bot(ZOOM, operation_id=OP)
    assert error.value.uncertain_creation
    assert error.value.__context__ is None
    assert len(calls) == 1
    safe(caplog.text + str(error.value))


@pytest.mark.parametrize(
    "data",
    [
        {},
        None,
        {"id": KEY, "status_changes": []},
        {**SUCCESS, "status_changes": [{}]},
        {**SUCCESS, "status_changes": [{"code": ZOOM}]},
        {**SUCCESS, "status_changes": None},
    ],
)
def test_bad_success(data):
    client = RecallClient(
        CONFIG,
        httpx.MockTransport(lambda req: httpx.Response(201, content=json.dumps(data))),
    )
    with pytest.raises(RecallError) as error:
        client.create_bot(MEET, operation_id=OP)
    assert error.value.reason is Failure.UNEXPECTED and error.value.uncertain_creation
    assert error.value.__context__ is None
    safe(str(error.value))


@pytest.mark.parametrize(
    "code,reason",
    [(404, Failure.UNKNOWN), (200, Failure.UNEXPECTED), (405, Failure.INVALID)],
)
def test_target_errors(code, reason):
    with pytest.raises(RecallError) as error:
        RecallClient(
            CONFIG, httpx.MockTransport(lambda req: httpx.Response(code, json=SUCCESS))
        ).retrieve_bot(OP)
    assert error.value.reason is reason


def test_bounded_reads():
    pauses = []

    def handle(req):
        if not pauses:
            return httpx.Response(429, headers={"Retry-After": "3"})
        if len(pauses) == 1:
            raise httpx.ReadTimeout(KEY)
        return httpx.Response(200, json=SUCCESS)

    assert (
        RecallClient(CONFIG, httpx.MockTransport(handle), sleep=pauses.append)
        .retrieve_bot(BOT)
        .id
        == BOT
    )
    assert pauses == [3, 1]


@pytest.mark.parametrize(
    "code,hint,count",
    [
        (429, "25", 1),
        (429, "bad", 1),
        (429, None, 1),
        (503, None, 3),
        (503, "bad", 1),
        (507, "30", 1),
    ],
)
def test_stop(code, hint, count):
    calls = []

    def handle(req):
        calls.append(req)
        return httpx.Response(code, headers={"Retry-After": hint} if hint else {})

    with pytest.raises(RecallError) as error:
        RecallClient(
            CONFIG, httpx.MockTransport(handle), sleep=lambda _: None
        ).retrieve_bot(BOT)
    assert len(calls) == count
    assert error.value.retry_after == (int(hint) if hint and hint.isdigit() else None)


def test_no_transport_fallback_or_invalid_ids():
    with pytest.raises(RecallError):
        RecallClient(CONFIG, None)
    client = RecallClient(CONFIG, httpx.MockTransport(lambda r: pytest.fail()))
    with pytest.raises(RecallError):
        client.retrieve_bot("../")
    with pytest.raises(RecallError):
        client.create_bot(MEET, operation_id=UUID(int=0))
    safe(diagnose(replace(CONFIG, mode=KEY, region=SECRET, language=ZOOM)))


@pytest.mark.parametrize("method", ["leave_call", "cancel_scheduled_bot"])
def test_no_write_retries(method):
    calls = []

    def handler(req):
        calls.append(req)
        return httpx.Response(503)

    client = RecallClient(CONFIG, httpx.MockTransport(handler))
    with pytest.raises(RecallError) as error:
        getattr(client, method)(BOT)
    assert error.value.reason is Failure.UNAVAILABLE
    assert not error.value.uncertain_creation
    assert len(calls) == 1


def test_explicit_reconciliation_uses_same_provider_key():
    # Simulate a committed bot whose response was lost, then a deliberate
    # same-operation replay from another client within Recall's cache window.
    created = {}

    def provider(req):
        key = req.headers["Idempotency-Key"]
        if key not in created:
            created[key] = req.content
            raise httpx.ReadTimeout("lost response")
        assert created[key] == req.content
        return httpx.Response(201, json=SUCCESS)

    with httpx.MockTransport(provider) as transport:
        with pytest.raises(RecallError) as error:
            RecallClient(CONFIG, transport).create_bot(MEET, operation_id=OP)
        assert error.value.uncertain_creation
        assert (
            RecallClient(CONFIG, transport).create_bot(MEET, operation_id=OP).id == BOT
        )
    assert list(created) == [str(OP)]


def test_unparseable_body_is_sanitised():
    with pytest.raises(RecallError) as error:
        RecallClient(
            CONFIG,
            httpx.MockTransport(
                lambda r: httpx.Response(201, text=KEY + SECRET + ZOOM)
            ),
        ).create_bot(ZOOM, operation_id=OP)
    assert error.value.uncertain_creation
    assert error.value.__context__ is None
    safe(str(error.value))


CANARIES = f"Authorization: Token {KEY} {SECRET} {ZOOM} raw-provider-body"


def assert_clean_failure(error, caplog):
    import traceback

    assert error.__cause__ is error.__context__ is None
    output = (
        str(error)
        + repr(error)
        + "".join(traceback.format_exception(error))
        + caplog.text
    )
    safe(output)
    for marker in ("Authorization:", "raw-provider-body", "X-Untrusted"):
        assert marker not in output


@pytest.mark.parametrize(
    "exc,reason",
    [
        (KeyError, Failure.UNEXPECTED),
        (LookupError, Failure.UNEXPECTED),
        (Exception, Failure.UNEXPECTED),
        (httpx.ReadTimeout, Failure.TIMEOUT),
        (httpx.ConnectError, Failure.UNAVAILABLE),
        (httpx.DecodingError, Failure.UNEXPECTED),
    ],
)
def test_combined_transport_canaries(exc, reason, caplog):
    caplog.set_level(logging.DEBUG)
    calls = []

    def fail(request):
        calls.append(request)
        raise exc(CANARIES)

    with pytest.raises(RecallError) as error:
        RecallClient(CONFIG, httpx.MockTransport(fail)).create_bot(
            ZOOM, operation_id=OP
        )
    assert len(calls) == 1 and error.value.uncertain_creation
    assert error.value.reason is reason
    assert_clean_failure(error.value, caplog)


def test_unexpected_parser_failure(monkeypatch, caplog):
    from app.integrations.recall.models import Bot

    def fail(*args):
        raise LookupError(CANARIES)

    monkeypatch.setattr(Bot, "parse", fail)
    client = RecallClient(
        CONFIG, httpx.MockTransport(lambda r: httpx.Response(201, json=SUCCESS))
    )
    with pytest.raises(RecallError) as error:
        client.create_bot(ZOOM, operation_id=OP)
    assert error.value.uncertain_creation and error.value.reason is Failure.UNEXPECTED
    assert_clean_failure(error.value, caplog)


SIGNALS = (KeyboardInterrupt, SystemExit, asyncio.CancelledError, CancelledError)


def test_control_flow_propagates():
    for signal in SIGNALS:

        def fail(request, signal=signal):
            raise signal()

        with pytest.raises(signal):
            RecallClient(CONFIG, httpx.MockTransport(fail)).create_bot(
                ZOOM, operation_id=OP
            )


def test_debug_transport_headers(caplog):
    import httpcore

    class Stream(httpcore.NetworkStream):
        def start_tls(self, *args, **kwargs):
            return self

        def write(self, buffer, **kwargs):
            pass

        def read(self, *args, **kwargs):
            return (
                f"HTTP/1.1 403 Forbidden\r\nX-Untrusted: {CANARIES}\r\n"
                "Content-Length: 0\r\n\r\n"
            ).encode()

        def close(self):
            pass

    class Backend(httpcore.NetworkBackend):
        def connect_tcp(self, *args, **kwargs):
            return Stream()

    # Use the real HTTPX/HTTP Core stack above a memory-only TCP/TLS stream.
    class MemoryTransport(httpx.HTTPTransport):
        handle_request = ORIGINAL_HANDLE_REQUEST

    caplog.set_level(logging.DEBUG)
    with MemoryTransport(trust_env=False) as transport:
        transport._pool._network_backend = Backend()
        with pytest.raises(RecallError) as error:
            RecallClient(CONFIG, transport).create_bot(ZOOM, operation_id=OP)
    assert error.value.reason is Failure.DENIED
    assert_clean_failure(error.value, caplog)
    assert Failure.DENIED.value in caplog.text


def test_log_policy_is_scoped(caplog):
    from concurrent.futures import ThreadPoolExecutor

    caplog.set_level(logging.DEBUG)

    def respond(request):
        for name in (
            "httpx",
            "httpcore.http11",
            "httpcore.connection",
            "httpcore.http2",
        ):
            logging.getLogger(name).debug(CANARIES)
        with ThreadPoolExecutor(max_workers=1) as pool:
            pool.submit(
                logging.getLogger("httpcore.http11").debug, "unrelated HTTP"
            ).result()
        logging.getLogger("app").debug("unrelated application")
        return httpx.Response(201, json=SUCCESS)

    RecallClient(CONFIG, httpx.MockTransport(respond)).create_bot(ZOOM, operation_id=OP)
    safe(caplog.text)
    assert "unrelated HTTP" in caplog.text and "unrelated application" in caplog.text


@pytest.mark.parametrize(
    "patch",
    [
        {"id": str(UUID(int=0))},
        {"id": BOT.hex},
        {"id": "{" + str(BOT) + "}"},
        {"id": None},
        {"status_changes": {}},
        {"status_changes": [None]},
        {"status_changes": [{"code": "done"}, {"code": 123}]},
        {"status_changes": [{"code": ""}]},
    ],
)
def test_invalid_projection(patch, caplog):
    response = {**SUCCESS, **patch, "metadata": {"private": CANARIES}}
    client = RecallClient(
        CONFIG, httpx.MockTransport(lambda r: httpx.Response(201, json=response))
    )
    with pytest.raises(RecallError) as error:
        client.create_bot(ZOOM, operation_id=OP)
    assert error.value.uncertain_creation and error.value.reason is Failure.UNEXPECTED
    assert_clean_failure(error.value, caplog)


def test_full_response_projection(caplog):
    from dataclasses import asdict

    caplog.set_level(logging.DEBUG)
    statuses = (
        "joining_call",
        "in_waiting_room",
        "in_call_not_recording",
        "recording_permission_denied",
        "recording_permission_allowed",
        "in_call_recording",
        "call_ended",
        "done",
    )
    response = {
        "id": str(BOT),
        "bot_name": "MinuteMate",
        "join_at": None,
        "meeting_url": {
            "platform": "zoom",
            "meeting_id": "123456789",
            "password": PASS,
        },
        "recording_config": json.loads(
            build_bot_request(CONFIG, ZOOM).body.get_secret_value()
        )["recording_config"],
        "recordings": [
            {"id": str(OP), "status": {"code": "done"}, "media_shortcuts": {}}
        ],
        "calendar_meetings": [],
        "metadata": {"private": CANARIES},
        "status_changes": [
            {
                "code": code,
                "sub_code": None,
                "message": CANARIES,
                "created_at": f"2026-12-01T10:{i:02}:00Z",
            }
            for i, code in enumerate((*statuses, "pwdcanary"))
        ],
    }
    client = RecallClient(
        CONFIG, httpx.MockTransport(lambda r: httpx.Response(200, json=response))
    )
    bot = client.retrieve_bot(BOT)
    output = (
        repr(bot)
        + repr(bot.statuses)
        + json.dumps(asdict(bot), default=str)
        + caplog.text
        + diagnose(CONFIG)
    )
    safe(output)
    assert "pwdcanary" not in output and "raw-provider-body" not in output
    assert asdict(bot) == {"id": BOT, "statuses": (*statuses, "unknown")}
    for changes, expected in [([], ()), ([{"code": "fatal"}], ("fatal",))]:
        response["status_changes"] = changes
        assert client.retrieve_bot(BOT).statuses == expected


@pytest.mark.parametrize(
    "method", ["retrieve_bot", "leave_call", "cancel_scheduled_bot"]
)
def test_nil_target_never_dispatched(method):
    client = RecallClient(
        CONFIG, httpx.MockTransport(lambda r: pytest.fail("dispatched"))
    )
    with pytest.raises(RecallError) as error:
        getattr(client, method)(UUID(int=0))
    assert error.value.reason is Failure.INVALID


@pytest.mark.parametrize(
    "read_error,close_error,expected",
    [
        (None, None, None),
        (None, OSError, Failure.UNAVAILABLE),
        (None, RuntimeError, Failure.UNEXPECTED),
        (httpx.ReadTimeout, OSError, Failure.TIMEOUT),
        (ValueError, OSError, Failure.UNEXPECTED),
        *[
            pair
            for signal in SIGNALS
            for pair in (
                (ValueError, signal, signal),
                (signal, OSError, signal),
                (None, signal, signal),
                (signal, SystemExit, signal),
            )
        ],
    ],
)
def test_response_cleanup(read_error, close_error, expected, caplog):
    caplog.set_level(logging.DEBUG)
    events = []

    def failure(cls):
        if cls is None:
            return None
        return cls() if cls in SIGNALS else cls(CANARIES + " " + MEET)

    primary, cleanup = failure(read_error), failure(close_error)

    class Stream(httpx.SyncByteStream):
        def __iter__(self):
            events.append("read")
            if primary is not None:
                raise primary
            yield json.dumps(SUCCESS).encode()

        def close(self):
            events.append("close")
            if cleanup is not None:
                raise cleanup

    def respond(request):
        events.append("dispatch")
        return httpx.Response(201, stream=Stream())

    client = RecallClient(CONFIG, httpx.MockTransport(respond))
    try:
        bot = client.create_bot(ZOOM, operation_id=OP)
    except (*SIGNALS, RecallError) as error:
        assert_clean_failure(error, caplog)
        if isinstance(expected, Failure):
            assert isinstance(error, RecallError)
            assert error.reason is expected and error.uncertain_creation
        else:
            assert type(error) is expected
            assert error is (primary if read_error in SIGNALS else cleanup)
    else:
        assert expected is None and bot.id == BOT
    assert events == ["dispatch", "read", "close"]
    safe(caplog.text)
