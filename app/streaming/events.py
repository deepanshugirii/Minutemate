"""Internal times are integer microseconds since recording start."""

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Literal


class Consent(StrEnum):
    UNKNOWN = "unknown"
    GRANTED = "granted"
    DENIED = "denied"
    WITHDRAWN = "withdrawn"


def valid_id(value: str) -> bool:
    return (
        isinstance(value, str)
        and 0 < len(value) <= 128
        and value.isprintable()
        and bool(value.strip())
    )


def valid_time(value: int) -> bool:
    return type(value) is int and 0 <= value < 2**63


@dataclass(frozen=True, slots=True)
class Event:
    session: str
    delivery: str
    at: int

    def __post_init__(self) -> None:
        if (
            not valid_id(self.session)
            or not valid_id(self.delivery)
            or not valid_time(self.at)
        ):
            raise ValueError("Invalid envelope")


@dataclass(frozen=True, slots=True)
class Control(Event):
    kind: Literal["start", "interrupt", "restore", "end", "failed", "uncertain"]
    reason: Literal["auth", "credits", "permission", "provider"] = "provider"

    def __post_init__(self) -> None:
        Event.__post_init__(self)
        if self.kind not in (
            "start",
            "interrupt",
            "restore",
            "end",
            "failed",
            "uncertain",
        ) or self.reason not in ("auth", "credits", "permission", "provider"):
            raise ValueError("Invalid control")


@dataclass(frozen=True, slots=True)
class Presence(Event):
    participant: str
    kind: Literal["join", "leave"]
    name: str = field(default="Speaker", repr=False)

    def __post_init__(self) -> None:
        Event.__post_init__(self)
        if (
            not valid_id(self.participant)
            or not valid_id(self.name)
            or self.kind not in ("join", "leave")
        ):
            raise ValueError("Invalid presence")


@dataclass(frozen=True, slots=True)
class Speech(Event):
    participant: str
    segment: str
    end: int
    text: str = field(repr=False)
    revision: int = 0
    kind: Literal["partial", "final", "correction"] = "final"
    # A provider interval cannot identify a logical utterance across timing changes.
    interval_id: bool = False

    def __post_init__(self) -> None:
        Event.__post_init__(self)
        if not (
            type(self.interval_id) is bool
            and valid_id(self.participant)
            and valid_id(self.segment)
            and valid_time(self.end)
            and self.at < self.end
            and valid_time(self.revision)
            and self.kind in ("partial", "final", "correction")
            and isinstance(self.text, str)
            and 0 < len(self.text) <= 8192
            and self.text.strip()
            and "\x00" not in self.text
        ):
            raise ValueError("Invalid segment")
        try:
            self.text.encode()
        except UnicodeError:
            raise ValueError("Invalid segment encoding") from None


@dataclass(frozen=True, slots=True)
class Decision(Event):
    """Trusted application action bound to one join delivery."""

    participant: str
    join: str
    choice: Consent

    def __post_init__(self) -> None:
        Event.__post_init__(self)
        if (
            not valid_id(self.participant)
            or not valid_id(self.join)
            or not isinstance(self.choice, Consent)
            or self.choice == Consent.UNKNOWN
        ):
            raise ValueError("Invalid decision")
