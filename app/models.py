"""Store review state separately from the immutable extraction evidence."""

from datetime import datetime
from typing import ClassVar

from sqlalchemy import JSON, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class ManualSubmission(Base):
    """Committed before dispatch. A matching meeting is the completion record."""

    __tablename__ = "manual_submissions"
    token_hash: Mapped[str] = mapped_column(primary_key=True)
    host: Mapped[str]
    meeting_id: Mapped[str] = mapped_column(unique=True)
    fingerprint: Mapped[str]
    version: Mapped[str]


class MeetingRow(Base):
    __tablename__ = "meetings"
    id: Mapped[str] = mapped_column(primary_key=True)
    host: Mapped[str]
    details: Mapped[dict] = mapped_column(JSON)
    version: Mapped[str]
    fallback: Mapped[bool]
    all_reviewed_at: Mapped[datetime | None]
    revision: Mapped[int] = mapped_column(default=1)
    __mapper_args__: ClassVar[dict] = {"version_id_col": revision}


class PointRow(Base):
    __tablename__ = "points"
    id: Mapped[str] = mapped_column(primary_key=True)
    meeting_id: Mapped[str] = mapped_column(ForeignKey("meetings.id"), index=True)
    evidence: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str]
    rewrite: Mapped[str]
    approved_by: Mapped[str | None]
    approved_at: Mapped[datetime | None]


class Edit(Base):
    __tablename__ = "edits"
    point_id: Mapped[str] = mapped_column(ForeignKey("points.id"), primary_key=True)
    before: Mapped[str]
    after: Mapped[str]
    actor: Mapped[str]
    edited_at: Mapped[datetime]


class Outbox(Base):
    __tablename__ = "outbox"
    point_id: Mapped[str] = mapped_column(ForeignKey("points.id"), primary_key=True)
    attempts: Mapped[int] = mapped_column(default=0)
    last_error: Mapped[str | None]
    due: Mapped[datetime]


class LLMCall(Base):
    """Operational metadata only. No prompt, response, speaker or exception message."""

    __tablename__ = "llm_calls"
    id: Mapped[int] = mapped_column(primary_key=True)
    timestamp: Mapped[datetime]
    run_id: Mapped[str] = mapped_column(index=True)
    invocation: Mapped[str]
    stage: Mapped[str]
    provider: Mapped[str]
    model: Mapped[str | None]
    version: Mapped[str]
    latency_ms: Mapped[float]
    input_tokens: Mapped[int | None]
    output_tokens: Mapped[int | None]
    total_tokens: Mapped[int | None]
    cost: Mapped[float | None]
    status: Mapped[str]
    error_type: Mapped[str | None]
    retries: Mapped[int]
    fallback_used: Mapped[bool]
    cache_hit: Mapped[bool] = mapped_column(default=False)


class HostSettings(Base):
    __tablename__ = "host_settings"
    host: Mapped[str] = mapped_column(primary_key=True)
    manual_minutes: Mapped[float | None]


class Entry(Base):
    __tablename__ = "team_entries"
    id: Mapped[int] = mapped_column(primary_key=True)
    host: Mapped[str]
    kind: Mapped[str]
    name: Mapped[str]
    description: Mapped[str]
    aliases: Mapped[str]


class Feedback(Base):
    __tablename__ = "feedback"
    id: Mapped[int] = mapped_column(primary_key=True)
    host: Mapped[str]
    created: Mapped[datetime]
    comment: Mapped[str]
    change: Mapped[str]
    before: Mapped[str]
    after: Mapped[str]
    evidence: Mapped[str]


class Capture(Base):
    """One offline creation reservation and at most one recording per bot."""

    __tablename__ = "captures"
    id: Mapped[str] = mapped_column(primary_key=True)
    host: Mapped[str]
    provider: Mapped[str] = mapped_column(default="recall")
    operation: Mapped[str] = mapped_column(unique=True)
    bot: Mapped[str | None] = mapped_column(unique=True)
    recording: Mapped[str | None] = mapped_column(unique=True)
    state: Mapped[str] = mapped_column(default="pending", index=True)
    created: Mapped[datetime]
    updated: Mapped[datetime]
    started: Mapped[datetime | None]
    ended: Mapped[datetime | None]
    cutoff: Mapped[datetime | None]
    failure: Mapped[str | None]
    finalisation: Mapped[str] = mapped_column(default="waiting")
    accepted: Mapped[int] = mapped_column(default=0)
    duplicates: Mapped[int] = mapped_column(default=0)
    excluded: Mapped[int] = mapped_column(default=0)
    revision: Mapped[int] = mapped_column(default=1)
    __mapper_args__: ClassVar[dict] = {"version_id_col": revision}


class Receipt(Base):
    __tablename__ = "capture_receipts"
    capture: Mapped[str] = mapped_column(ForeignKey("captures.id"), primary_key=True)
    channel: Mapped[str] = mapped_column(primary_key=True)
    delivery: Mapped[str] = mapped_column(primary_key=True)
    received: Mapped[datetime] = mapped_column(index=True)


class DemoRun(Base):
    """Created atomically with the reservation after host attestation."""

    __tablename__ = "demo_runs"
    capture: Mapped[str] = mapped_column(ForeignKey("captures.id"), primary_key=True)
    title: Mapped[str]
    platform: Mapped[str]
    scenario: Mapped[str]
    step: Mapped[int] = mapped_column(default=0)
    stop: Mapped[str] = mapped_column(default="")


class DemoWorkspace(Base):
    """Permanent marker prevents opening a simulation database for real delivery."""

    __tablename__ = "demo_workspace"
    id: Mapped[int] = mapped_column(primary_key=True)
