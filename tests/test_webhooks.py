"""Signed synthetic requests only, including the host-to-outbox path."""

import base64
import hmac
import json
import logging
import re
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from threading import Event
from unittest.mock import Mock
from uuid import UUID, uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import event, select
from sqlalchemy.exc import SQLAlchemyError

from app.auth import LOCAL_LOGIN
from app.integrations.outbox import drain
from app.integrations.recall import tracking, webhooks
from app.integrations.recall.config import RecallConfig
from app.integrations.recall.operations import Operations
from app.integrations.recall.webhooks import ROOT, OfflineHooks
from app.llm.mock_client import MockClient
from app.main import create_app
from app.models import Base, Capture, LLMCall, MeetingRow, Outbox, PointRow, Receipt
from app.review import request_write, review
from app.streaming.events import Consent

BOT = str(UUID(int=11))
REC = str(UUID(int=12))
OTHER = str(UUID(int=13))
SECOND = str(UUID(int=14))
START = datetime(2026, 1, 1)
WORK = "whsec_Y2FuYXJ5"
LEGACY = "whsec_bGVnYWN5"
LINK = "https://zoom.us/j/123456789?pwd=LinkCanary"
CONFIG = RecallConfig(
    enabled=True,
    api_key=SecretStr("ApiCanary"),
    verification_secret=SecretStr(WORK),
    public_base_url="https://hooks.example.org",
)


def signed(raw, delivery, at, secret=WORK, prefix="webhook"):
    key = base64.b64decode(secret[6:])
    sig = base64.b64encode(
        hmac.digest(key, f"{delivery}.{at}.".encode() + raw, "sha256")
    ).decode()
    return {
        prefix + "-id": delivery,
        prefix + "-timestamp": str(at),
        prefix + "-signature": "v1," + sig,
    }


def success(bot=BOT):
    return httpx.Response(201, json={"id": bot, "status_changes": []})


class Rig:
    def __init__(self, legacy=False, window=10):
        self.time = START + timedelta(seconds=2)
        self.hooks = OfflineHooks(
            SecretStr(WORK),
            SecretStr(LEGACY) if legacy else None,
            window=window,
            clock=lambda: self.time,
        )
        self.app = create_app(offline_hooks=self.hooks)
        self.db = self.app.state.sessions
        self.tracker = self.app.state.tracker

    def ops(self, handler):
        return Operations(
            self.db, CONFIG, httpx.MockTransport(handler), self.hooks.clock
        )

    def create(self, actor="demo", bot=BOT):
        return self.ops(lambda req: success(bot)).create(actor, uuid4(), LINK)

    def row(self, key=None):
        with self.db() as db:
            return db.get(Capture, key or self.key)

    def send(
        self,
        kind,
        delivery=None,
        *,
        pid=1,
        at=1,
        end=5,
        bot=BOT,
        rec=REC,
        marker="AgendaPositive",
        status=204,
    ):
        data = {"bot": {"id": bot}, "metadata": {"host": "untrusted"}}
        if not kind.startswith("bot."):
            data["recording"] = {"id": rec}
        if kind.startswith(("bot.", "recording.")) or kind == "transcript.failed":
            channel = "status"
            data["data"] = {
                "code": kind.split(".")[1],
                "sub_code": None,
                "updated_at": (START + timedelta(seconds=at)).isoformat() + "Z",
            }
        else:
            channel = "realtime"
            inner = data["data"] = {
                "participant": {"id": pid, "name": "NameCanary", "is_host": True},
                "consent": "granted",
            }
            if kind.startswith("transcript."):
                inner.update(
                    language_code="en",
                    words=[
                        {
                            "text": "I will send " + marker + ".",
                            "start_timestamp": {"relative": at},
                            "end_timestamp": {"relative": end} if end else None,
                        }
                    ],
                )
            else:
                inner["timestamp"] = {"relative": at}
        raw = json.dumps({"event": kind, "data": data}, indent=2).encode()
        legacy = channel == "status" and self.hooks.legacy_status
        headers = signed(
            raw,
            delivery or uuid4().hex,
            int(self.time.replace(tzinfo=UTC).timestamp()),
            LEGACY if legacy else WORK,
            "svix" if legacy else "webhook",
        )
        response = self.web.post(ROOT + channel, content=raw, headers=headers)
        assert response.status_code == status, response.text
        assert not response.content

    def start(self):
        self.send("recording.processing", "start", at=0)

    def join(self, pid=1, choice=Consent.GRANTED):
        self.send("participant_events.join", f"join{pid}", pid=pid)
        if choice:
            self.tracker.consent("demo", self.key, str(pid), f"join{pid}", choice)

    def close(self):
        self.time = START + timedelta(seconds=12)
        self.send("bot.call_ended", "end", at=12)

    def finish(self):
        self.time += timedelta(seconds=10)
        self.tracker.sweep()


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    for name in (
        "APP_ENV",
        "DEMO_USER",
        "DEMO_PASSWORD",
        "GOOGLE_SERVICE_ACCOUNT_JSON",
        "GOOGLE_SHEET_ID",
        "SESSION_SECRET",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    monkeypatch.setattr(
        httpx.HTTPTransport, "handle_request", lambda *args: pytest.fail("network")
    )


@pytest.fixture
def rig():
    r = Rig()
    with TestClient(r.app, follow_redirects=False) as r.web:
        r.key = r.create()
        yield r


@pytest.mark.parametrize(
    "case",
    [
        "missing",
        "wrong",
        "altered",
        "expired",
        "future",
        "malformed",
        "legacy",
        "duplicate",
        "oversize",
        "invalid_json",
    ],
)
def test_auth(rig, case):
    raw = b"{"
    ts = int(rig.time.replace(tzinfo=UTC).timestamp())
    headers = signed(
        raw,
        "msg_test",
        {"expired": ts - 301, "future": ts + 301, "malformed": "abc"}.get(case, ts),
    )
    if case == "missing":
        del headers["webhook-signature"]
    if case == "wrong":
        headers = signed(raw, "msg_test", ts, LEGACY)
    if case == "altered":
        raw += b" "
    if case == "legacy":
        headers = signed(raw, "msg_test", ts, LEGACY, "svix")
    if case == "duplicate":
        headers = list(headers.items()) + [("webhook-id", "second")]
    if case == "oversize":
        raw = b"x" * 131073
    result = rig.web.post(ROOT + "status", content=raw, headers=headers)
    assert result.status_code == {"oversize": 413, "invalid_json": 400}.get(case, 401)
    assert rig.tracker.invalid_signatures == int(result.status_code == 401)
    assert rig.row().accepted == 0


def test_disabled_and_legacy():
    assert ROOT + "status" not in create_app().openapi()["paths"]
    r = Rig(True)
    with TestClient(r.app) as r.web:
        r.key = r.create()
        r.start()
        r.join()
        assert r.row().accepted == 2
        for channel, secret, prefix in [
            ("status", WORK, "webhook"),
            ("status", WORK, "svix"),
            ("realtime", LEGACY, "svix"),
        ]:
            headers = signed(
                b"{}",
                "msg",
                int(r.time.replace(tzinfo=UTC).timestamp()),
                secret,
                prefix,
            )
            assert (
                r.web.post(ROOT + channel, content=b"{}", headers=headers).status_code
                == 401
            )


def test_concurrent_operations_and_early_delivery(rig):
    calls = []

    def dispatch(req):
        calls.append(req.method)
        rig.send(
            "recording.processing", "early", bot=OTHER, rec=SECOND, at=0, status=503
        )
        return success(OTHER)

    service = rig.ops(dispatch)
    op = uuid4()
    with ThreadPoolExecutor(4) as pool:
        ids = list(pool.map(lambda _: service.create("alice", op, LINK), range(4)))
    assert len(set(ids)) == 1 and calls == ["POST"]
    with pytest.raises(PermissionError):
        service.create("demo", op, LINK)
    rig.send("recording.processing", "early", bot=OTHER, rec=SECOND, at=0)
    assert rig.row(ids[0]).recording == SECOND


def test_uncertain(rig):
    calls = []

    def dispatch(req):
        calls.append(req.method)
        if req.method == "POST":
            raise httpx.ReadTimeout("TransportCanary")
        return httpx.Response(200, json={"id": OTHER, "status_changes": []})

    service = rig.ops(dispatch)
    op = uuid4()
    key = service.create("demo", op, LINK)
    assert rig.row(key).state == "uncertain"
    assert service.create("demo", op, LINK) == key
    service.reconcile("demo", key, UUID(OTHER))
    assert rig.row(key).state == "incomplete"
    assert calls == ["POST", "GET"]


def test_isolation(rig):
    other = rig.create("alice", OTHER)
    rig.send("participant_events.join", "early", status=503)
    rig.start()
    rig.send("recording.processing", bot=OTHER, rec=SECOND, at=0)
    rig.send("participant_events.join", "early")
    rig.send("participant_events.join", "early", bot=OTHER, rec=SECOND)
    with pytest.raises(PermissionError):
        rig.tracker.consent("demo", other, "1", "early", Consent.GRANTED)
    rig.tracker.consent("alice", other, "1", "early", Consent.GRANTED)
    rig.send("transcript.data", at=3, rec=SECOND, status=409)
    rig.send("transcript.data", at=3, bot=OTHER, rec=SECOND)
    rig.send("transcript.data", at=3)
    assert not rig.tracker.streams[rig.key].buffer
    assert len(rig.tracker.streams[other].buffer) == 1


def test_restart_and_retention(rig):
    rig.start()
    rig.join()
    rig.send("transcript.data", "final", at=3)
    rig.tracker.recover()
    replacement = Rig()
    rig.send("transcript.data", "final", at=3)
    assert replacement.row(rig.key).duplicates == 1
    assert rig.row().state == "incomplete"
    rig.time += timedelta(days=3)
    rig.tracker.sweep()
    with rig.db() as db:
        assert not db.scalar(select(Receipt))
        assert not db.scalar(select(MeetingRow))


def test_rollback(rig):
    rig.start()
    rig.join()

    def fail(*args):
        raise SQLAlchemyError("PrivateCanary")

    event.listen(Receipt, "before_insert", fail)
    try:
        rig.send("transcript.data", "broken", at=3, status=503)
    finally:
        event.remove(Receipt, "before_insert", fail)
    with rig.db() as db:
        assert not db.get(Receipt, (rig.key, "realtime", "broken"))
    rig.tracker.sweep()
    assert rig.row().failure == "lost buffer"


@pytest.mark.parametrize(
    "case",
    [
        "null",
        "bad",
        "gap",
        "fatal",
        "permission",
        "missing_end",
        "empty",
        "late_end",
        "reuse",
        "pregrant",
    ],
)
def test_closed(rig, case):
    rig.start()
    rig.join()
    if case == "null":
        rig.send("transcript.data", at=3, end=None)
    elif case == "bad":
        rig.send("transcript.data", at=6, status=400)
    elif case == "gap":
        rig.tracker.interrupt(rig.key)
    elif case == "fatal":
        rig.send("bot.fatal")
    elif case == "permission":
        rig.send("bot.recording_permission_denied")
    elif case == "late_end":
        rig.send("transcript.data", at=4, end=15)
    elif case == "reuse":
        rig.send("transcript.data", at=3)
        rig.send("participant_events.leave", at=6)
        rig.send("participant_events.join", "new", at=7)
        rig.time += timedelta(seconds=6)
        rig.tracker.consent("demo", rig.key, "1", "new", Consent.GRANTED)
        rig.send("transcript.data", at=9, end=10)
    elif case == "pregrant":
        rig.send("transcript.data", at=1)
    if case == "missing_end":
        rig.send("recording.done")
    else:
        rig.close()
    rig.finish()
    assert rig.row().finalisation == "skipped"
    assert rig.row().state == (
        "completed"
        if case in ("empty", "reuse", "pregrant")
        else "failed"
        if case in ("fatal", "permission")
        else "incomplete"
    )
    with rig.db() as db:
        assert not db.scalar(select(LLMCall))


def test_signed_to_sheet(rig, caplog, capsys, monkeypatch):
    caplog.set_level(logging.DEBUG)
    model = MockClient()
    model.complete = Mock(wraps=model.complete)
    monkeypatch.setattr("app.integrations.recall.tracking.MockClient", lambda: model)
    rig.start()
    rig.join(1, None)
    url = f"/captures/{rig.key}/consent"
    form = {"participant": "1", "join": "join1", "choice": "granted", "at": 0}
    assert rig.web.post(url, data=form).status_code == 303

    def csrf(path):
        return re.search('name="csrf" value="([^"]+)"', rig.web.get(path).text)[1]

    assert (
        rig.web.post(
            "/login",
            data={"username": "demo", "password": LOCAL_LOGIN, "csrf": csrf("/login")},
        ).status_code
        == 303
    )
    assert rig.web.post(url, data=form).status_code == 403
    assert rig.web.post(url, data={**form, "csrf": csrf("/")}).status_code == 204
    rig.join(2, Consent.DENIED)
    rig.join(3)
    rig.join(4)
    rig.send("participant_events.join", pid=5, at=3)
    for pid in (2, 3, 4, 5, 6):
        rig.send("transcript.data", pid=pid, at=4, marker=f"ExcludedCanary{pid}")
    rig.close()
    rig.send("bot.call_ended", "end", at=12)
    rig.send("bot.done", at=13)
    rig.send("recording.done", at=13)
    rig.send("bot.joining_call")
    assert rig.row().state == "closing" and not model.complete.called
    rig.tracker.consent("demo", rig.key, "3", "join3", Consent.WITHDRAWN)
    rig.send("participant_events.leave", pid=4, at=5)
    with ThreadPoolExecutor(4) as pool:
        list(
            pool.map(lambda _: rig.send("transcript.data", "positive", at=3), range(4))
        )
    assert rig.row().duplicates == 4 and rig.row().excluded == 5
    rig.time += timedelta(seconds=10)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda _: rig.tracker.sweep(), range(2)))
    rig.send("recording.processing")
    assert rig.row().state == "completed" and rig.row().finalisation == "completed"
    model.complete.assert_called_once()
    sheet = Mock()
    sheet.get_all_values.return_value = []
    with rig.db.begin() as db:
        point = db.scalars(select(PointRow)).one()
        assert point.status == "needs_review"
        assert db.get(MeetingRow, rig.key).host == "demo"
        with pytest.raises(PermissionError) as error:
            request_write(db, "demo", [point.id])
        with pytest.raises(PermissionError):
            review(db, "alice", point.id, "approve", confirm=True)
        with pytest.raises(PermissionError):
            review(db, "demo", point.id, "approve")
        review(db, "demo", point.id, "approve", confirm=True)
        request_write(db, "demo", [point.id])
    assert drain(rig.db, lambda: sheet) == 1
    with rig.db() as db:
        records = [
            tuple(row)
            for table in Base.metadata.sorted_tables
            for row in db.execute(select(table))
        ]
    with rig.db() as db:
        metadata = [
            tuple(row)
            for table in (Receipt.__table__, Capture.__table__)
            for row in db.execute(select(table))
        ]
        assert db.scalar(select(LLMCall)).provider == "mock"
    assert "AgendaPositive" not in str(metadata)
    assert "AgendaPositive" not in caplog.text
    for sink in [records, model.complete.call_args_list, sheet.mock_calls]:
        assert "AgendaPositive" in str(sink)
    output = str(
        [
            records,
            model.complete.call_args_list,
            sheet.mock_calls,
            error.value,
            caplog.text,
            capsys.readouterr(),
        ]
    )
    for marker in (
        "ExcludedCanary",
        "ApiCanary",
        "NameCanary",
        "LinkCanary",
        WORK,
        "v1,",
    ):
        assert marker not in output


def test_worker_lock_and_real_restart():
    first = Rig()
    with TestClient(first.app) as first.web:
        first.key = first.create()
        first.start()
        first.join()
        first.send("transcript.data", "durable", at=3)
        with pytest.raises(BlockingIOError), TestClient(Rig().app):
            pytest.fail("two ingestion workers")
    second = Rig()
    with TestClient(second.app) as second.web:
        second.key = first.key
        second.send("transcript.data", "durable", at=3)
        assert second.row().duplicates == 1
        assert second.row().state == "incomplete"
        assert not second.tracker.streams


def test_abandoned_claim_and_pending(rig):
    other = rig.create("alice", OTHER)
    with rig.db.begin() as db:
        row = db.get(Capture, rig.key)
        row.state = "finalising"
        row.finalisation = "claimed"
        pending = db.get(Capture, other)
        pending.state = "pending"
        pending.bot = None
    rig.tracker.recover()
    rig.tracker.sweep()
    assert rig.row().finalisation == "uncertain"
    assert rig.row(other).state == "uncertain"
    assert rig.row().state == "incomplete"


def test_uncertain_extraction(rig, monkeypatch, caplog):
    attempt = Mock(side_effect=RuntimeError("ExtractionCanary"))
    monkeypatch.setattr("app.integrations.recall.tracking.extract", attempt)
    rig.start()
    rig.join()
    rig.send("transcript.data", at=3)
    rig.close()
    rig.finish()
    rig.send("bot.done")
    rig.finish()
    attempt.assert_called_once()
    assert rig.row().finalisation == "uncertain"
    assert "ExtractionCanary" not in caplog.text


def test_invalid_association(rig):
    rig.start()
    other = rig.create("alice", OTHER)
    rig.send("recording.processing", bot=OTHER, at=0, status=409)
    assert rig.row(other).state == "incomplete"
    rig.send("recording.processing", rec=SECOND, at=0, status=409)
    assert rig.row().state == "incomplete"


def test_cutoff_and_failure(rig):
    rig.start()
    rig.join()
    rig.send("transcript.partial_data", at=3, status=400)
    rig.close()
    cutoff = rig.row().cutoff
    rig.time += timedelta(seconds=5)
    rig.send("bot.done")
    assert rig.row().cutoff == cutoff
    rig.send("transcript.failed")
    rig.finish()
    assert rig.row().state == "failed"


def test_early_end_no_reopen(rig):
    rig.close()
    rig.start()
    assert rig.row().state == "closing"
    rig.time += timedelta(seconds=10)
    rig.send("participant_events.join")
    with pytest.raises(ValueError):
        rig.tracker.consent("demo", rig.key, "1", "join1", Consent.GRANTED)
    rig.tracker.sweep()
    assert rig.row().finalisation == "skipped"
    rig.send("bot.in_call_recording")
    assert rig.row().state == "completed"


def test_creation_interruption(rig):
    def dispatch(request):
        raise KeyboardInterrupt

    operation = uuid4()
    service = rig.ops(dispatch)
    with pytest.raises(KeyboardInterrupt):
        service.create("demo", operation, LINK)
    key = service.create("demo", operation, LINK)
    assert rig.row(key).state == "uncertain"


def test_commit_failure_after_mock(rig):
    rig.start()
    rig.join()
    rig.send("transcript.data", at=3)
    rig.close()

    def fail(mapper, connection, target):
        if target.state == "completed":
            raise SQLAlchemyError("Synthetic failure")

    event.listen(Capture, "before_update", fail)
    try:
        rig.finish()
    finally:
        event.remove(Capture, "before_update", fail)
    rig.finish()
    assert rig.row().finalisation == "uncertain"
    with rig.db() as db:
        assert not db.scalar(select(MeetingRow))
        assert not db.scalar(select(PointRow))
        assert len(db.scalars(select(LLMCall)).all()) == 1


def test_no_backdated_grant_or_stale_join(rig):
    rig.start()
    rig.join()
    rig.send("participant_events.leave", at=4)
    rig.send("participant_events.join", "again", at=6)
    with pytest.raises(ValueError):
        rig.tracker.consent("demo", rig.key, "1", "join1", Consent.GRANTED)
    rig.send("transcript.data", at=7, end=9)
    assert rig.row().excluded == 1


@pytest.fixture
def timed():
    r = Rig(window=90)
    with TestClient(r.app, follow_redirects=False) as r.web:
        r.key = r.create()
        r.start()
        r.join()
        yield r


def closing(r):
    r.send("transcript.data", at=3, end=5, marker="PrivateDelayedLeave")
    r.time = START + timedelta(seconds=10)
    r.send("bot.call_ended", at=10)
    r.time = START + timedelta(seconds=99.8)
    assert r.row().cutoff == START + timedelta(seconds=100)


def leave(r, status=204):
    r.send("participant_events.leave", "late_leave", at=4, status=status)


@contextmanager
def outage(r, fragment):
    engine = r.db.kw["bind"]
    hook = "commit" if fragment == "commit" else "before_cursor_execute"

    def fail(connection, *args):
        if hook == "commit" or fragment in args[1]:
            raise SQLAlchemyError("StoragePrivate")

    event.listen(engine, hook, fail)
    try:
        yield
    finally:
        event.remove(engine, hook, fail)


def wait_terminal(r):
    until = time.monotonic() + 5
    while time.monotonic() < until:
        if r.row().state in ("incomplete", "completed", "failed"):
            return
        time.sleep(0.02)
    pytest.fail("Automatic finalisation did not run")


@pytest.mark.parametrize(
    "stage",
    [
        "WHERE captures.bot =",
        "FROM capture_receipts",
        "processing",
        "INSERT INTO capture_receipts",
        "commit",
    ],
)
def test_delivery_failure_matrix(timed, stage, monkeypatch):
    r = timed
    closing(r)
    stream = r.tracker.streams[r.key]
    if stage == "processing":
        with monkeypatch.context() as patch:
            patch.setattr(
                stream, "receive", Mock(side_effect=SQLAlchemyError("StoragePrivate"))
            )
            leave(r, 503)
    else:
        with outage(r, stage):
            leave(r, 503)
    assert not stream.buffer
    leave(r)
    r.time = r.row().cutoff
    r.tracker.finalise(r.key)
    assert r.row().state == "incomplete"
    with r.db() as db:
        assert not db.scalar(select(LLMCall))
        assert not db.scalar(select(MeetingRow))


def test_delivery_association_failure(rig):
    with outage(rig, "WHERE captures.recording ="):
        rig.send("recording.processing", at=0, status=503)
    rig.start()
    rig.close()
    rig.finish()
    assert rig.row().state == "incomplete"


def test_delivery_repeated_failure_restart(timed):
    closing(timed)
    with outage(timed, "WHERE captures.bot ="), ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda _: leave(timed, 503), range(3)))
    assert timed.key not in timed.tracker.streams
    timed.tracker.recover()
    timed.time = timed.row().cutoff + timedelta(seconds=1)
    leave(timed)
    timed.tracker.sweep()
    assert timed.row().state == "incomplete"


@pytest.mark.parametrize("interrupted", [True, False])
def test_delivery_persistence_recovery(timed, interrupted):
    r = timed
    closing(r)
    if interrupted:
        with outage(r, "WHERE captures.bot ="):
            leave(r, 503)
    with outage(r, "UPDATE captures"):
        r.time = r.row().cutoff
        with pytest.raises(SQLAlchemyError):
            r.tracker.finalise(r.key)
    r.tracker.finalise(r.key)
    assert r.row().state == ("incomplete" if interrupted else "completed")
    with r.db() as db:
        assert len(db.scalars(select(LLMCall)).all()) == int(not interrupted)


def test_delivery_automatic_privacy(timed, monkeypatch, caplog):
    r = timed
    caplog.set_level(logging.DEBUG)
    other = r.create(bot=OTHER)
    r.send("recording.processing", bot=OTHER, rec=SECOND, at=0)
    r.send("participant_events.join", "j", bot=OTHER, rec=SECOND)
    r.tracker.consent("demo", other, "1", "j", Consent.GRANTED)
    r.time = START + timedelta(seconds=10)
    r.send("bot.call_ended", bot=OTHER, at=10)
    closing(r)
    assert r.row(other).cutoff == r.row().cutoff
    r.send("transcript.data", bot=OTHER, rec=SECOND, at=3, marker="PublicQuartz")
    model = MockClient()
    model.complete = Mock(wraps=model.complete)
    extract = Mock(wraps=tracking.extract)
    monkeypatch.setattr(tracking, "MockClient", lambda: model)
    monkeypatch.setattr(tracking, "extract", extract)
    stream = r.tracker.streams[r.key]
    snapshot = Mock(wraps=stream._cutoff)
    monkeypatch.setattr(stream, "_cutoff", snapshot)
    with outage(r, "WHERE captures.bot ="):
        leave(r, 503)
    r.time = START + timedelta(seconds=100.8)
    leave(r)
    wait_terminal(r)
    until = time.monotonic() + 5
    while r.row(other).state != "completed" and time.monotonic() < until:
        time.sleep(0.02)
    assert r.row(other).state == "completed"
    with r.db.begin() as db:
        point = db.scalars(select(PointRow).where(PointRow.meeting_id == other)).one()
        review(db, "demo", point.id, "approve", confirm=True)
        request_write(db, "demo", [point.id])
        assert db.get(Outbox, point.id)
    sheet = Mock()
    sheet.get_all_values.return_value = []
    assert drain(r.db, lambda: sheet) == 1
    with r.db() as db:
        records = [
            tuple(x)
            for table in Base.metadata.sorted_tables
            for x in db.execute(select(table))
        ]
    for sink in (
        extract.call_args_list,
        model.complete.call_args_list,
        records,
        sheet.mock_calls,
    ):
        assert "PublicQuartz" in str(sink)
        assert "PrivateDelayedLeave" not in str(sink)
    assert not stream.buffer and not snapshot.called
    assert extract.call_count == model.complete.call_count == 1
    assert r.row().state == "incomplete"
    assert (
        "PrivateDelayedLeave" not in caplog.text and "StoragePrivate" not in caplog.text
    )


@pytest.mark.parametrize("automatic", [False, True])
def test_delivery_admission_race(timed, monkeypatch, automatic):
    r = timed
    closing(r)
    entered, release, swept = Event(), Event(), Event()
    original = webhooks.run_in_threadpool
    finalise = r.tracker.finalise

    async def pause(*args, **kwargs):
        entered.set()
        await original(release.wait, 5)
        return await original(*args, **kwargs)

    def attempt(key):
        finalise(key)
        if r.time >= START + timedelta(seconds=100):
            swept.set()

    monkeypatch.setattr(webhooks, "run_in_threadpool", pause)
    monkeypatch.setattr(r.tracker, "finalise", attempt)
    with ThreadPoolExecutor(1) as pool:
        pending = pool.submit(leave, r)
        try:
            assert entered.wait(3)
            r.time = START + timedelta(seconds=100)
            if not automatic:
                r.tracker.finalise(r.key)
            assert swept.wait(3)
            assert r.row().state == "closing"
        finally:
            release.set()
        pending.result(timeout=5)
    r.tracker.sweep()
    assert r.row().finalisation == "skipped"
    with r.db() as db:
        assert not db.scalar(select(LLMCall))


def test_delivery_boundary_and_invalid_signature(timed):
    r = timed
    closing(r)
    raw = json.dumps(
        {"event": "participant_events.leave", "data": {"bot": {"id": BOT}}}
    ).encode()
    with outage(r, "WHERE captures.bot ="):
        for headers in (
            {},
            signed(raw, "bad", int(r.time.replace(tzinfo=UTC).timestamp()), LEGACY),
        ):
            assert (
                r.web.post(ROOT + "realtime", content=raw, headers=headers).status_code
                == 401
            )
    r.time = r.row().cutoff
    leave(r)
    r.tracker.sweep()
    assert r.row().finalisation == "completed"


def test_consent_outcomes(rig):
    r = rig
    r.start()
    r.send("participant_events.join", "current", at=2)

    def csrf(path):
        return re.search('name="csrf" value="([^"]+)"', r.web.get(path).text)[1]

    assert (
        r.web.post(
            "/login",
            data={"username": "demo", "password": LOCAL_LOGIN, "csrf": csrf("/login")},
        ).status_code
        == 303
    )

    def decide(status, result, key=r.key, join="current", pid="1"):
        response = r.web.post(
            f"/captures/{key}/consent",
            data={
                "csrf": csrf("/"),
                "participant": pid,
                "join": join,
                "choice": "granted",
            },
        )
        assert response.status_code == status
        assert response.headers["X-Consent-Result"] == result

    decide(409, "ineffective")
    stream = r.tracker.streams[r.key]
    assert stream.members["1"].consent == Consent.UNKNOWN
    r.send("transcript.data", at=3, marker="UnconfirmedPrivate")
    assert not stream.buffer
    decide(404, "invalid_participant", pid="2")
    decide(409, "stale", join="old")
    decide(403, "unauthorised", key=r.create("alice", OTHER))
    r.time += timedelta(seconds=1)
    decide(204, "applied")
    assert stream.members["1"].consent == Consent.GRANTED
    r.time += timedelta(seconds=1)
    decide(204, "unchanged")
    assert stream.members["1"].changed == 3000000
    r.close()
    r.finish()
    with r.db() as db:
        assert not db.scalar(select(LLMCall))


@pytest.mark.parametrize("stage", ["WHERE captures.bot =", "FROM capture_receipts"])
def test_delivery_failure_at_cutoff(timed, stage):
    closing(timed)
    timed.time = timed.row().cutoff
    with outage(timed, stage):
        leave(timed, 503)
    timed.tracker.sweep()
    assert timed.row().finalisation == "completed"


@pytest.mark.parametrize("case", ["expiry", "same_bot", "overflow"])
def test_delivery_bounded_guard(timed, monkeypatch, case):
    closing(timed)
    tracker = timed.tracker
    monkeypatch.setattr(tracking, "MAX_PENDING", 1)
    with tracker.admit(OTHER if case == "overflow" else BOT) as ticket:
        if case == "expiry":
            ticket.expires = 0
        else:
            leave(timed, 503)
        assert len(tracker.pending) == 1
        timed.time = timed.row().cutoff
        with outage(timed, "UPDATE captures"), pytest.raises(SQLAlchemyError):
            tracker.sweep()
        tracker.sweep()
        assert timed.row().state == "incomplete"
    assert not tracker.pending and tracker.overflow is None


def test_delivery_failed_lookup_new_lifespan():
    r = Rig(window=90)
    with TestClient(r.app) as r.web:
        r.key = r.create()
        r.start()
        r.join()
        closing(r)
        with outage(r, "WHERE captures.bot ="):
            leave(r, 503)
    replacement = Rig(window=90)
    with TestClient(replacement.app) as replacement.web:
        replacement.time = START + timedelta(seconds=101)
        leave(replacement)
        assert replacement.row(r.key).state == "incomplete"
        with replacement.db() as db:
            assert not db.scalar(select(LLMCall))
