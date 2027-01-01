"""Service boundary for the authenticated host interface."""

import os
from datetime import UTC, date, datetime
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.llm.base import LLMClient, Stats
from app.llm.mock_client import MockClient
from app.models import Edit, MeetingRow, Outbox, PointRow
from app.parsing.readers import safe_filename
from app.pipeline.runner import run
from app.schemas import Meeting


def now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def ingest(
    db: Session,
    meeting: Meeting,
    transcript: str,
    confirmed: bool,
    version: str = "v2_optimised",
    client: LLMClient | None = None,
) -> list[str]:
    if not confirmed or not meeting.opted_in_speakers:
        raise PermissionError("Confirm consent first")
    stats = Stats()
    filename = safe_filename(meeting.source_filename)
    run_id = uuid4().hex
    points = run(
        version,
        meeting.meeting_id,
        run_id,
        transcript,
        meeting.opted_in_speakers,
        meeting_date=meeting.meeting_date,
        filename=filename,
        client=client,
        stats=stats,
    )
    details = meeting.model_dump(mode="json", exclude={"host_id", "all_reviewed_at"})
    details["source_filename"] = filename
    details["run_id"] = run_id
    details["provider"] = (
        "rules"
        if version == "v0_rules"
        else "mock"
        if isinstance(client, MockClient)
        else os.getenv("LLM_PROVIDER", "mock")
    )
    db.add(
        MeetingRow(
            id=meeting.meeting_id,
            host=meeting.host_id,
            details=details,
            version=version,
            fallback=stats.fallback,
            all_reviewed_at=None if points else now(),
        )
    )
    db.flush()
    for p in points:
        db.add(
            PointRow(
                id=p.point_id,
                meeting_id=meeting.meeting_id,
                evidence=p.model_dump(mode="json"),
                rewrite=p.rewrite,
                status="needs_review",
            )
        )
    db.flush()
    return [p.point_id for p in points]


def owned(db: Session, actor: str, point_id: str) -> tuple[MeetingRow, PointRow]:
    p = db.get(PointRow, point_id)
    meeting = db.get(MeetingRow, p.meeting_id) if p else None
    if not p or not meeting or meeting.host != actor:
        raise PermissionError("Point unavailable")
    return meeting, p


def review(
    db: Session,
    actor: str,
    point_id: str,
    decision: str,
    *,
    edit: str | None = None,
    owner: str | None = None,
    due: str | None = None,
    confirm: bool = False,
) -> None:
    meeting, p = owned(db, actor, point_id)
    if p.status != "needs_review" or decision not in ("approve", "reject", "edit"):
        raise ValueError("Invalid review transition")
    if decision == "reject":
        p.status = "rejected"
    else:
        if "low_confidence" in p.evidence["flags"] and not confirm:
            raise PermissionError("Explicit confirmation required")
        if decision == "edit":
            # Keep model evidence intact alongside the host's explicit corrections.
            changes = {}
            if p.evidence["type"] == "action":
                if owner is not None and owner != (p.evidence["owner"] or ""):
                    changes["review_owner"] = owner
                if due is not None and due != (p.evidence["due_date"] or ""):
                    changes["review_due"] = (
                        date.fromisoformat(due).isoformat() if due else ""
                    )
            if not edit or not edit.strip() or (edit == p.rewrite and not changes):
                raise ValueError("Supply a changed rewrite")
            db.add(
                Edit(
                    point_id=p.id,
                    before=p.rewrite,
                    after=edit,
                    actor=actor,
                    edited_at=now(),
                )
            )
            p.evidence = {**p.evidence, **changes}
            p.rewrite = edit
        p.status = "edited" if decision == "edit" else "approved"
        p.approved_by = actor
        p.approved_at = now()
    # Detect competing reviews and roll back the whole transaction on conflict.
    meeting.revision += 1
    db.flush()
    pending = select(PointRow.id).where(
        PointRow.meeting_id == meeting.id, PointRow.status == "needs_review"
    )
    if db.scalar(pending) is None:
        meeting.all_reviewed_at = now()


def approved(point: PointRow) -> bool:
    return point.status in ("approved", "edited") and bool(
        point.approved_by and point.approved_at
    )


def request_write(db: Session, actor: str, point_ids: list[str]) -> None:
    # Read authoritative state for the complete selection before enqueuing any row.
    points = [owned(db, actor, key)[1] for key in dict.fromkeys(point_ids)]
    if not all(approved(p) or p.status == "written" for p in points):
        raise PermissionError("Host approval required")
    for p in points:
        if p.status != "written" and not db.get(Outbox, p.id):
            db.add(Outbox(point_id=p.id, due=now()))
