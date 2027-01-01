"""One explicitly created session per recording. No implicit session on webhook receipt."""

from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from threading import Lock, Timer
from time import monotonic

from app.streaming.events import Consent, Control, Decision, Presence, Speech, valid_id
from app.streaming.transcript_csv import fits_upload


class State(StrEnum):
    CREATED = "created"
    CONNECTING = "connecting"
    ACTIVE = "active"
    INTERRUPTED = "interrupted"
    FINALISING = "finalising"
    COMPLETED = "completed"
    INCOMPLETE = "incomplete"
    FAILED = "failed"


TERMINAL = {State.COMPLETED, State.INCOMPLETE, State.FAILED}


@dataclass
class Member:
    label: str
    join: str
    changed: int
    consent: Consent = Consent.UNKNOWN
    left: int | None = None


@dataclass(frozen=True, slots=True)
class Observation:
    """Text-free bounds across all deliveries for one key in the open grant."""

    start: int
    end: int
    interval_id: bool

    def include(self, event: Speech) -> "Observation":
        return Observation(
            min(self.start, event.at),
            max(self.end, event.end),
            self.interval_id or event.interval_id,
        )


class Session:
    def __init__(
        self,
        key: str,
        finish: Callable[[list[tuple[str, str]]], None],
        *,
        limit: int = 10000,
        idle: int = 900,
    ):
        if not valid_id(key) or limit <= 0 or idle <= 0:
            raise ValueError("Invalid session settings")
        self.key = key
        self.finish = finish
        self.limit = limit
        self.idle = idle
        self.last = 0.0
        self.lock = Lock()
        self.timer: Timer | None = None
        self.state = State.CREATED
        self.start_at = 0
        self.members: dict[str, Member] = {}
        self.seen: set[tuple[bool, str]] = set()
        self.buffer: dict[tuple[str, str], Speech] = {}
        # Keys observed in the current grant, including text-free partials.
        self.period_keys: dict[tuple[str, str], Observation] = {}
        self.uncertain_ids: set[str] = set()
        self.counts = (0, 0)
        self.blocked: set[tuple[str, str]] = set()
        self.size = 0
        self.gap = False
        self.accepted = self.excluded = self.removed = self.duplicates = 0
        self.extraction = "skipped"
        self.reason = ""

    def connect(self) -> None:
        with self.lock:
            if self.state == State.CREATED:
                self.last = monotonic()
                self.state = State.CONNECTING
                self._schedule(self.idle)

    def _schedule(self, delay: float) -> None:
        self.timer = Timer(delay, self._sweep)
        self.timer.daemon = True
        self.timer.start()

    def _sweep(self) -> None:
        with self.lock:
            self._timeout()
            if self.state not in TERMINAL and self.state != State.FINALISING:
                self._schedule(max(0, self.last + self.idle - monotonic()))

    def _close(self, state: State, reason: str = "") -> None:
        if self.timer:
            self.timer.cancel()
            self.timer = None
        self.state = state
        self.reason = reason
        self.buffer.clear()
        self.size = 0
        self.seen.clear()
        self.period_keys.clear()
        self.uncertain_ids.clear()
        self.counts = self._counts()
        self.members.clear()
        self.finish = None
        self.blocked.clear()

    def abort(self) -> None:
        """Release volatile evidence after an external interruption."""
        with self.lock:
            if self.state not in TERMINAL and self.state != State.FINALISING:
                self._close(State.INCOMPLETE, "interrupted")

    def expire(self) -> None:
        """Check idle deadline on demand in addition to the watchdog."""
        with self.lock:
            self._timeout()

    def _timeout(self) -> None:
        if (
            self.state in (State.CONNECTING, State.ACTIVE, State.INTERRUPTED)
            and monotonic() - self.last >= self.idle
        ):
            self._close(State.INCOMPLETE, "idle")

    def receive(self, event: Control | Presence | Speech) -> None:
        if not isinstance(event, (Control, Presence, Speech)):
            raise TypeError("Provider event required")
        self._handle(event)

    def decide(self, event: Decision) -> None:
        if not isinstance(event, Decision):
            raise TypeError("Application decision required")
        self._handle(event)

    def _handle(self, event: Control | Presence | Speech | Decision) -> None:
        rows = []
        with self.lock:
            if event.session != self.key:
                raise ValueError("Wrong session")
            self._timeout()
            if self.state in TERMINAL or self.state == State.FINALISING:
                return
            key = (isinstance(event, Decision), event.delivery)
            if key in self.seen:
                self.duplicates += int(isinstance(event, Speech))
                return
            if len(self.seen) >= self.limit:
                self._close(State.INCOMPLETE, "capacity")
                return
            self.seen.add(key)
            self.last = monotonic()
            if isinstance(event, Control):
                if event.kind == "end" and self.state == State.ACTIVE and not self.gap:
                    rows = self._cutoff(event.at)
                else:
                    self._control(event)
            elif self.state not in (State.ACTIVE, State.INTERRUPTED):
                self._close(State.INCOMPLETE, "unexpected order")
            elif isinstance(event, Speech):
                self._speech(event)
            else:
                self._identity(event)
            if not rows:
                return
            finish = self.finish
            self.finish = None
        # No further decisions or deliveries can enter this snapshot.
        try:
            finish(rows)
        except Exception:  # noqa: BLE001 - downstream errors may contain evidence
            with self.lock:
                self.extraction = "failed"
                self._close(State.FAILED, "extraction")
            return
        with self.lock:
            self.extraction = "completed"
            self._close(State.COMPLETED)

    def _control(self, event: Control) -> None:
        if event.kind == "uncertain":
            self._close(State.INCOMPLETE, "uncertain timing")
        elif event.kind == "failed":
            self._close(State.FAILED, event.reason)
        elif event.kind == "start":
            if self.state == State.CONNECTING:
                self.start_at = event.at
                self.state = State.ACTIVE
            elif self.state == State.CREATED:
                self._close(State.INCOMPLETE, "not connected")
        elif event.kind == "interrupt" and self.state in (
            State.ACTIVE,
            State.INTERRUPTED,
        ):
            self.state = State.INTERRUPTED
            self.gap = True
            self.buffer.clear()
            self.size = 0
        elif event.kind == "restore" and self.state == State.INTERRUPTED:
            self.state = State.ACTIVE
        else:
            self._close(State.INCOMPLETE, "stream gap or invalid transition")

    def _remove(self, key: tuple[str, str]) -> None:
        self.period_keys.pop(key, None)
        self.blocked.add(key)
        old = self.buffer.pop(key, None)
        if old:
            self.size -= len(old.text.encode())
            self.removed += 1

    def _exclude_intervals(self, pid: str) -> None:
        # A shifted interval could be a previously excluded utterance, even
        # when the evidence of that exclusion arrives after a final.
        if pid in self.uncertain_ids:
            return
        self.uncertain_ids.add(pid)
        for key, observation in list(self.period_keys.items()):
            if key[0] == pid and observation.interval_id:
                self._remove(key)

    def _identity(self, event: Presence | Decision) -> None:
        pid = event.participant
        m = self.members.get(pid)
        if isinstance(event, Decision):
            if (
                not m
                or m.join != event.join
                or (m.left is not None and event.choice == Consent.GRANTED)
            ):
                return
            if event.at < m.changed and event.choice != Consent.GRANTED:
                # Stable keys from any previous period were retired on grant.
                # Interval-only rows cannot prove they belong to the new one.
                self._exclude_intervals(pid)
                return
            if event.at < m.changed or (
                event.at == m.changed and event.choice == Consent.GRANTED
            ):
                return
            # A new grant retires the previous period even if its withdrawal
            # is still in flight. A later stale decision cannot reopen it.
            if m.consent != Consent.UNKNOWN or event.choice != Consent.GRANTED:
                self.uncertain_ids.add(pid)
            m.changed = event.at
            m.consent = event.choice
        else:
            if m and event.at <= max(m.changed, m.left or 0):
                # Ambiguous presence order cannot safely establish continuous identity.
                self._close(State.INCOMPLETE, "identity order")
                return
            if event.kind == "join":
                if m:
                    self.uncertain_ids.add(pid)
                label = f"{event.name.title()} ({len(self.seen)})"
                self.members[pid] = Member(label, event.delivery, event.at)
            elif m and m.left is None:
                m.left = event.at
                for key, observation in list(self.period_keys.items()):
                    if key[0] == pid and observation.end >= event.at:
                        if observation.interval_id:
                            self._exclude_intervals(pid)
                        else:
                            self._remove(key)
                return
            else:
                self._close(State.INCOMPLETE, "unknown leave")
                return
        # Only one live grant per join. Retire outstanding partials too.
        for key in list(self.period_keys):
            if key[0] == pid:
                self._remove(key)

    def _eligible(self, pid: str, bounds: Observation) -> bool:
        member = self.members.get(pid)
        return bool(
            member
            and member.consent == Consent.GRANTED
            and bounds.start > max(member.changed, self.start_at)
            and (member.left is None or bounds.end < member.left)
            and not (bounds.interval_id and pid in self.uncertain_ids)
        )

    def _invalidate(self, key: tuple[str, str], bounds: Observation) -> None:
        if bounds.interval_id:
            self._exclude_intervals(key[0])
        self._remove(key)
        self.excluded += 1

    def _speech(self, event: Speech) -> None:
        key = (event.participant, event.segment)
        previous = self.period_keys.get(key)
        bounds = (
            previous.include(event)
            if previous
            else Observation(event.at, event.end, event.interval_id)
        )
        # Revision rank determines text only. Even a stale delivery can revoke it.
        if (
            self.gap
            or key in self.blocked
            or (previous and previous.interval_id != event.interval_id)
            or not self._eligible(event.participant, bounds)
        ):
            self._invalidate(key, bounds)
            return
        self.period_keys[key] = bounds
        self._select_text(key, event)

    def _select_text(self, key: tuple[str, str], event: Speech) -> None:
        old = self.buffer.get(key)
        if old and (event.kind == "partial" or event.revision < old.revision):
            self.duplicates += 1
            return
        if old and event.revision == old.revision:
            if (event.at, event.end, event.text) == (old.at, old.end, old.text):
                self.duplicates += 1
                return
            # Conflicting evidence at the same priority has no safe winner.
            self._invalidate(key, self.period_keys[key])
            return
        if event.kind == "partial":
            return
        self.size += len(event.text.encode()) - (len(old.text.encode()) if old else 0)
        if self.size > 1_000_000:
            self._close(State.INCOMPLETE, "capacity")
            return
        self.buffer[key] = event
        self.accepted += 1

    def _cutoff(self, end: int) -> list[tuple[str, str]]:
        # Under lock, freeze one snapshot for at most one callback invocation.
        self.state = State.FINALISING
        if end < self.start_at or any(
            self.period_keys[key].end > end for key in self.buffer
        ):
            self._close(State.INCOMPLETE, "invalid end")
            return []
        ordered = sorted(
            self.buffer.values(), key=lambda s: (s.at, s.end, s.participant, s.segment)
        )
        rows = [
            (self.members[s.participant].label, s.text)
            for s in ordered
            if self._eligible(
                s.participant, self.period_keys[(s.participant, s.segment)]
            )
        ]
        if rows and not fits_upload(rows):
            self._close(State.INCOMPLETE, "capacity")
            return []
        if not rows:
            self._close(State.COMPLETED)
        return rows

    def _counts(self) -> tuple[int, int]:
        return len(self.members), sum(
            m.consent == Consent.GRANTED for m in self.members.values()
        )

    def summary(self) -> dict:
        with self.lock:
            participants, consenting = (
                self.counts if self.state in TERMINAL else self._counts()
            )
            return {
                "session_status": self.state.value,
                "participants": participants,
                "consenting": consenting,
                "accepted": self.accepted,
                "excluded": self.excluded,
                "duplicates": self.duplicates,
                "removed": self.removed,
                "finalised": self.state == State.COMPLETED,
                "extraction": self.extraction,
                "reason": self.reason,
            }
