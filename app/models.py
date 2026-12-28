"""Store review state separately from the immutable extraction evidence."""

from datetime import datetime
from typing import ClassVar

from sqlalchemy import JSON, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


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
