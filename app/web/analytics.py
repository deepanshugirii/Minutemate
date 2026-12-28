"""Measure only meetings from the signed-in host. Eval calls use separate run IDs."""

from collections import Counter
from datetime import datetime
from statistics import mean

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Edit, HostSettings, LLMCall, MeetingRow, Outbox, PointRow
from evals.metrics import percentile, ratio


def meetings(db: Session, host: str) -> list[MeetingRow]:
    result = db.scalars(select(MeetingRow).where(MeetingRow.host == host))
    return sorted(result, key=lambda m: m.details["uploaded_at"], reverse=True)


def metrics(db: Session, host: str) -> dict:
    history = meetings(db, host)
    points = db.scalars(
        select(PointRow).join(MeetingRow).where(MeetingRow.host == host)
    ).all()
    edited = db.scalars(
        select(Edit).join(PointRow).join(MeetingRow).where(MeetingRow.host == host)
    ).all()
    pending = db.scalars(
        select(Outbox).join(PointRow).join(MeetingRow).where(MeetingRow.host == host)
    ).all()
    run_ids = [m.details["run_id"] for m in history if "run_id" in m.details]
    calls = db.scalars(select(LLMCall).where(LLMCall.run_id.in_(run_ids))).all()
    times = [
        (
            m.all_reviewed_at - datetime.fromisoformat(m.details["uploaded_at"])
        ).total_seconds()
        / 60
        for m in history
        if m.all_reviewed_at
    ]
    durations = [c.latency_ms for c in calls]
    approved = sum(bool(p.approved_at) for p in points)
    rejected = sum(p.status == "rejected" for p in points)
    reviewed = approved + rejected
    settings = db.get(HostSettings, host)
    errors = sum(c.status != "ok" for c in calls)
    return {
        "meetings": len(history),
        "points": len(points),
        "approved": approved,
        "edited": len(edited),
        "rejected": rejected,
        "pending": len(points) - reviewed,
        "approval_rate": ratio(approved, reviewed),
        "edit_rate": ratio(len(edited), reviewed),
        "average_minutes": mean(times) if times else None,
        "manual_minutes": settings.manual_minutes if settings else None,
        "latency_p50": percentile(durations, 0.5) if durations else None,
        "latency_p95": percentile(durations, 0.95) if durations else None,
        "calls": len(calls),
        "errors": errors + sum(j.attempts for j in pending),
        "fallback_count": sum(m.fallback for m in history),
        "cache_hit_rate": ratio(sum(c.cache_hit for c in calls), len(calls)),
        "outbox": len(pending),
        "tokens_per_meeting": ratio(sum(c.total_tokens for c in calls), len(history))
        if calls and not errors and all(c.total_tokens is not None for c in calls)
        else None,
        "cost_per_meeting": ratio(sum(c.cost for c in calls), len(history))
        if calls and not errors and all(c.cost is not None for c in calls)
        else None,
        "kinds": dict(Counter(p.evidence["type"] for p in points)),
        "tool_calls": None,
        "tool_failures": None,
    }
