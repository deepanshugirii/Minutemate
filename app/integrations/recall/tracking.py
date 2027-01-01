"""One local worker serialises volatile consent state with durable receipts."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from threading import Lock
from time import monotonic
from uuid import UUID, uuid4

from sqlalchemy import delete, select
from sqlalchemy.orm import Session as Transaction
from sqlalchemy.orm import sessionmaker

from app.llm.mock_client import MockClient
from app.models import Capture, DemoRun, Receipt
from app.review import now
from app.streaming.events import Consent, Control, Decision, Presence, Speech
from app.streaming.ingestion import extract
from app.streaming.providers.recall import map_verified
from app.streaming.session import TERMINAL, Session, State

from .operations import owned

MAX_PENDING = 1024
OPEN = ("joining", "active", "closing")
END = {"bot.call_ended", "bot.done", "recording.done"}
FAIL = {
    "bot.fatal",
    "bot.recording_permission_denied",
    "recording.failed",
    "recording.deleted",
    "transcript.failed",
    "participant_events.failed",
}
STATUS = (
    END
    | FAIL
    | {
        "recording.processing",
        "bot.joining_call",
        "bot.in_waiting_room",
        "bot.in_call_not_recording",
        "bot.recording_permission_allowed",
        "bot.in_call_recording",
    }
)


def identifier(value: str) -> str:
    if not isinstance(value, str) or not UUID(value).int or str(UUID(value)) != value:
        raise ValueError
    return value


def timestamp(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError
    return parsed.astimezone(UTC).replace(tzinfo=None)


def micros(delta: timedelta) -> int:
    return delta // timedelta(microseconds=1)


class ConsentConflict(ValueError):
    """A safe, machine-readable reason the decision was not applied."""


@dataclass(eq=False, slots=True)
class Admission:
    bot: str
    at: datetime
    expires: float = field(default_factory=lambda: monotonic() + 30)
    failed: bool = False

    def affects(self, row: Capture) -> bool:
        return self.bot == row.bot and (not row.cutoff or self.at < row.cutoff)


class Tracker:
    def __init__(
        self,
        factory: sessionmaker,
        clock: Callable[[], datetime] = now,
        window: int = 90,
    ):
        if type(window) is not int or not 1 <= window <= 600:
            raise ValueError("Invalid closing window")
        self.factory = factory
        self.clock = clock
        self.window = timedelta(seconds=window)
        self.lock = Lock()
        self.streams: dict[str, Session] = {}
        # Only the ingestion lock may nest the admission lock. Never hold
        # the latter over I/O, a thread handoff or a wait for ingestion.
        self.gate = Lock()
        self.pending: set[Admission] = set()
        self.overflow: datetime | None = None
        self.bindings: dict[str, tuple[str, datetime | None]] = {}
        self.invalid_signatures = 0
        self.worker_errors = 0

    @contextmanager
    def admit(self, bot: str) -> Iterator[Admission | None]:
        with self.gate:
            at = self.clock()
            if len(self.pending) >= MAX_PENDING:
                # Reuse a matching guard on retry storms. For a new bot at
                # capacity retain just one conservative interruption boundary.
                for pending in self.pending:
                    if pending.bot == bot:
                        pending.failed = True
                        pending.at = min(pending.at, at)
                        break
                else:
                    self.overflow = min(self.overflow or at, at)
                ticket = None
            else:
                ticket = Admission(bot, at)
                self.pending.add(ticket)
        try:
            yield ticket
        except BaseException:
            if ticket:
                with self.gate:
                    ticket.failed = True
            raise
        else:
            if ticket:
                with self.gate:
                    if not ticket.failed:
                        self.pending.discard(ticket)

    def discard(self, key: str) -> None:
        self.bindings.pop(key, None)
        stream = self.streams.pop(key, None)
        if stream:
            stream.abort()

    def stop(self, row: Capture, reason: str, state: str = "incomplete") -> None:
        self.discard(row.id)
        row.state = state
        row.failure = reason
        row.updated = self.clock()
        row.finalisation = "uncertain" if row.finalisation == "claimed" else "skipped"

    def recover(self) -> None:
        with self.lock, self.factory.begin() as db:
            for key in list(self.streams):
                self.discard(key)
            for row in db.scalars(
                select(Capture).where(
                    Capture.state.in_((*OPEN, "pending", "finalising"))
                )
            ):
                if row.state == "pending":
                    row.state = "uncertain"
                    row.failure = "dispatch interrupted"
                    row.updated = self.clock()
                else:
                    self.stop(row, "worker interrupted")

    def receive(
        self, channel: str, delivery: str, payload: dict, ticket: Admission
    ) -> int:
        bot = ticket.bot
        with self.lock:
            with self.gate:
                if ticket.failed or ticket not in self.pending:
                    return 503
            key = None
            try:
                with self.factory.begin() as db:
                    row = db.scalar(select(Capture).where(Capture.bot == bot))
                    if row is None:
                        return 503
                    key = row.id
                    if row.state == "finalising":
                        return 204
                    if db.get(Receipt, (key, channel, delivery)):
                        row.duplicates += 1
                        return 204
                    if row.state not in OPEN or (
                        row.cutoff and ticket.at >= row.cutoff
                    ):
                        return 204
                    if row.accepted >= 10000:
                        self.stop(row, "capacity")
                        return 204
                    try:
                        result = self.route(db, row, channel, payload, delivery)
                    except (
                        TypeError,
                        KeyError,
                        ValueError,
                        OverflowError,
                        AttributeError,
                        RecursionError,
                    ):
                        self.stop(row, "invalid evidence")
                        return 400
                    if result != 204:
                        return result
                    row.updated = self.clock()
                    if key in self.streams:
                        self.bindings[key] = (bot, row.cutoff)
                    row.accepted += 1
                    db.add(
                        Receipt(
                            capture=key,
                            channel=channel,
                            delivery=delivery,
                            received=row.updated,
                        )
                    )
                return 204
            except BaseException:
                # Rollback cannot rewind a consent decision or in-memory write.
                # A SELECT can fail before we know the primary key. Only
                # previously validated bindings may identify a live buffer.
                if key is None:
                    key = next(
                        (
                            k
                            for k, (trusted, _) in self.bindings.items()
                            if trusted == bot
                        ),
                        None,
                    )
                if key:
                    _, cutoff = self.bindings.get(key, (bot, None))
                    if not cutoff or ticket.at < cutoff:
                        self.discard(key)
                raise

    def route(
        self, db: Transaction, row: Capture, channel: str, payload: dict, delivery: str
    ) -> int:
        data = payload["data"]
        event = payload["event"]
        if channel == "realtime" and event not in (
            "participant_events.join",
            "participant_events.leave",
            "transcript.data",
        ):
            return 400
        if channel == "status" and event not in STATUS:
            return 400
        if channel == "realtime" or not event.startswith("bot.") or "recording" in data:
            recording = identifier(data["recording"]["id"])
            if row.recording and row.recording != recording:
                if event == "recording.processing":
                    self.stop(row, "multiple recordings")
                return 409
            if (
                event == "recording.processing"
                and not row.recording
                and db.scalar(select(Capture.id).where(Capture.recording == recording))
            ):
                self.stop(row, "recording conflict")
                return 409
            if (
                not row.recording
                and event != "recording.processing"
                and event not in FAIL
            ):
                return 503
        stream = self.streams.get(row.id)
        if row.recording and not stream:
            self.stop(row, "lost buffer")
            return 204
        if channel == "realtime":
            if not stream:
                return 503
            evidence = map_verified(payload, delivery, row.bot, row.recording)
            if (
                isinstance(evidence, Speech)
                and data["data"].get("language_code", "en") != "en"
            ):
                raise ValueError
            if isinstance(evidence, Presence):
                # Keep provider display names out of evidence and diagnostics.
                evidence = Presence(
                    evidence.session,
                    evidence.delivery,
                    evidence.at,
                    evidence.participant,
                    evidence.kind,
                )
            stream.receive(evidence)
            self.sync(row, stream)
            return 204

        change = data["data"]
        if change["code"] != event.split(".")[1]:
            raise ValueError
        when = timestamp(change["updated_at"])
        if event in FAIL:
            self.stop(row, event, "failed")
        elif event == "recording.processing" and row.recording:
            if when != row.started:
                self.stop(row, "ambiguous start")
        elif event == "recording.processing":
            row.recording = recording
            row.started = when
            if not row.cutoff:
                row.state = "active"
            key, host = row.id, row.host

            def saved(tx: Transaction) -> None:
                # Commit review evidence and completion together or neither.
                claim = owned(tx, host, key)
                if claim.state != "finalising" or claim.finalisation != "claimed":
                    raise PermissionError
                claim.state = claim.finalisation = "completed"
                claim.updated = self.clock()

            demo = db.get(DemoRun, key)
            title = demo.title if demo else "Simulated stand-up"
            stream = Session(
                recording,
                lambda rows: extract(
                    self.factory,
                    key,
                    host,
                    when.date(),
                    rows,
                    MockClient(),
                    title=title,
                    on_saved=saved,
                ),
            )
            self.streams[row.id] = stream
            stream.connect()
            stream.receive(Control(recording, "internal:start", 0, "start"))
        elif event in END:
            if not row.cutoff:
                row.state = "closing"
                row.cutoff = self.clock() + self.window
            if event == "bot.call_ended":
                row.ended = min(row.ended or when, when)
        return 204

    def sync(self, row: Capture, stream: Session) -> None:
        info = stream.summary()
        row.excluded = info["excluded"] + info["removed"]
        if stream.state in TERMINAL:
            self.stop(row, info["reason"] or "interrupted")

    def consent(
        self, actor: str, key: str, pid: str, join: str, choice: Consent
    ) -> str:
        with self.lock:
            changed = False
            try:
                with self.factory.begin() as db:
                    row = owned(db, actor, key)
                    stream = self.streams.get(key)
                    now = self.clock()
                    if not stream or (row.cutoff and now >= row.cutoff):
                        raise ConsentConflict("stale")
                    at = micros(now - row.started)
                    with stream.lock:
                        member = stream.members.get(pid)
                        if not member:
                            raise ConsentConflict("invalid_participant")
                        if member.join != join or (
                            choice == Consent.GRANTED and member.left is not None
                        ):
                            raise ConsentConflict("stale")
                        if choice == Consent.UNKNOWN:
                            raise ValueError("Invalid decision")
                        if at >= member.changed and member.consent == choice:
                            return "unchanged"
                        if choice == Consent.GRANTED and at <= member.changed:
                            raise ConsentConflict(
                                "stale" if at < member.changed else "ineffective"
                            )
                    decision = Decision(
                        row.recording, uuid4().hex, at, pid, join, choice
                    )
                    changed = True
                    stream.decide(decision)
                    row.updated = self.clock()
                    self.sync(row, stream)
                    # A stale refusal still purges ambiguous interval evidence.
                    if (
                        stream.state in TERMINAL
                        or member.changed != at
                        or member.consent != choice
                    ):
                        return "stale"
                    return "applied"
            except BaseException:
                if changed:
                    self.discard(key)
                raise

    def interrupt(self, key: str) -> None:
        with self.lock, self.factory.begin() as db:
            row = db.get(Capture, key)
            if row and row.state in OPEN:
                self.stop(row, "delivery gap")

    def resolve_failures(self) -> None:
        with self.lock:
            with self.gate:
                for ticket in self.pending:
                    if monotonic() >= ticket.expires:
                        ticket.failed = True
                failed = {ticket for ticket in self.pending if ticket.failed}
                overflow = self.overflow
                self.overflow = None
            if not failed and not overflow:
                return
            try:
                with self.factory.begin() as db:
                    for row in db.scalars(
                        select(Capture).where(Capture.state.in_(OPEN))
                    ):
                        if (
                            overflow and (not row.cutoff or overflow < row.cutoff)
                        ) or any(ticket.affects(row) for ticket in failed):
                            self.stop(
                                row, "lost buffer" if row.recording else "delivery gap"
                            )
            except BaseException:
                with self.gate:
                    if overflow:
                        self.overflow = min(self.overflow or overflow, overflow)
                raise
            with self.gate:
                self.pending.difference_update(failed)

    def sweep(self) -> None:
        self.resolve_failures()
        with self.lock, self.factory.begin() as db:
            terminal = select(Capture.id).where(
                Capture.state.in_(("completed", "incomplete", "failed"))
            )
            db.execute(
                delete(Receipt).where(
                    Receipt.capture.in_(terminal),
                    Receipt.received < self.clock() - timedelta(days=2),
                )
            )
            keys = list(db.scalars(select(Capture.id).where(Capture.state.in_(OPEN))))
        for key in keys:
            self.finalise(key)

    def finalise(self, key: str) -> None:
        with self.lock:
            with self.factory.begin() as db:
                row = db.get(Capture, key)
                if row.state not in OPEN:
                    return
                stream = self.streams.get(key)
                if row.recording and not stream:
                    self.stop(row, "lost buffer")
                    return
                if stream:
                    stream.expire()
                    self.sync(row, stream)
                    if row.state not in OPEN:
                        return
                if not row.cutoff or self.clock() < row.cutoff:
                    if not row.cutoff and self.clock() - row.created > timedelta(
                        hours=6
                    ):
                        self.stop(row, "session timeout")
                    return
                # At/after cutoff no newly admitted delivery can qualify.
                # Earlier requests stay visible through commit or rollback.
                with self.gate:
                    if (self.overflow and self.overflow < row.cutoff) or any(
                        ticket.affects(row) for ticket in self.pending
                    ):
                        return
                if not stream or not row.ended or row.ended <= row.started:
                    self.stop(row, "missing timing")
                    return
                end = micros(row.ended - row.started)
                row.state = "finalising"
                row.finalisation = "claimed"
                row.updated = self.clock()
            # Versioned claim has committed before detaching the only buffer.
            self.streams.pop(key)
            self.bindings.pop(key, None)
        stream.receive(Control(stream.key, "internal:end", end, "end"))
        if stream.extraction == "completed":
            return
        with self.lock, self.factory.begin() as db:
            row = db.get(Capture, key)
            if row.state != "finalising":
                return
            row.state = stream.state.value
            row.failure = stream.reason or None
            row.finalisation = (
                "uncertain" if stream.state == State.FAILED else stream.extraction
            )
            row.updated = self.clock()
