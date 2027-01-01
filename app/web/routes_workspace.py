import json
import math
from pathlib import Path

from fastapi import APIRouter, Request
from sqlalchemy import select
from starlette.responses import Response

from app.models import Entry, Feedback, HostSettings, MeetingRow, PointRow
from app.review import now
from app.web.analytics import meetings, metrics
from app.web.captures import history as captures
from app.web.pages import field, page, redirect

router = APIRouter()


@router.get("/")
def home(request: Request) -> Response:
    with request.app.state.sessions() as db:
        host = request.session["host"]
        history = meetings(db, host)
        counts = {m.id: [0, 0] for m in history}
        for p in db.scalars(
            select(PointRow).join(MeetingRow).where(MeetingRow.host == host)
        ):
            counts[p.meeting_id][0] += 1
            counts[p.meeting_id][1] += int(p.status == "needs_review")
        return page(
            request,
            "home",
            history=history,
            counts=counts,
            runs=captures(db, host) if request.app.state.simulation else [],
            stats=metrics(db, host),
        )


@router.get("/dashboard")
def dashboard(request: Request) -> Response:
    with request.app.state.sessions() as db:
        host = request.session["host"]
        return page(
            request,
            "dashboard",
            runs=captures(db, host) if request.app.state.simulation else [],
            stats=metrics(db, host),
            history=meetings(db, host),
        )


@router.post("/dashboard")
def baseline(request: Request) -> Response:
    value = field(request, "minutes", 20, False)
    minutes = float(value) if value else None
    if minutes is not None and (not math.isfinite(minutes) or minutes <= 0):
        raise ValueError
    with request.app.state.sessions.begin() as db:
        db.merge(HostSettings(host=request.session["host"], manual_minutes=minutes))
    return redirect(request, "/dashboard", "Baseline saved.")


@router.get("/evals")
def evaluations(request: Request) -> Response:
    latest = {}
    for path in sorted(Path("evals/results").glob("*.json")):
        result = json.loads(path.read_text())
        if (
            result.get("reportable")
            and result.get("synthetic")
            and result["config"]["provider"] != "mock"
        ):
            latest[result["config"]["split"], result["version"]] = result
    return page(request, "evals", results=[latest[k] for k in sorted(latest)])


@router.get("/glossary")
def glossary(request: Request) -> Response:
    with request.app.state.sessions() as db:
        entries = db.scalars(
            select(Entry)
            .where(Entry.host == request.session["host"])
            .order_by(Entry.name)
        ).all()
        return page(request, "glossary", entries=entries)


@router.post("/glossary")
def save_entry(request: Request) -> Response:
    host = request.session["host"]
    key = field(request, "id", 20, False)
    with request.app.state.sessions.begin() as db:
        entry = db.get(Entry, int(key)) if key else Entry(host=host)
        if not entry or entry.host != host:
            raise PermissionError
        if key and request.state.form.get("delete"):
            db.delete(entry)
        else:
            entry.name = field(request, "name", 80)
            entry.kind = field(request, "kind")
            if entry.kind not in ("Term", "Person"):
                raise ValueError
            entry.description = field(request, "description", 500)
            entry.aliases = field(request, "aliases", 300, False)
            db.add(entry)
    return redirect(request, "/glossary", "Team reference updated.")


@router.get("/feedback")
def feedback(request: Request) -> Response:
    with request.app.state.sessions() as db:
        rows = db.scalars(
            select(Feedback)
            .where(Feedback.host == request.session["host"])
            .order_by(Feedback.created.desc())
        ).all()
        return page(request, "feedback", rows=rows)


@router.post("/feedback")
def record(request: Request) -> Response:
    with request.app.state.sessions.begin() as db:
        key = field(request, "id", 20, False)
        host = request.session["host"]
        row = db.get(Feedback, int(key)) if key else Feedback(host=host, created=now())
        if not row or row.host != host:
            raise PermissionError
        row.comment = field(request, "comment", 2000)
        row.change = field(request, "change", 2000, False)
        row.before = field(request, "before", 200, False)
        row.after = field(request, "after", 200, False)
        row.evidence = field(request, "evidence", 500, False)
        db.add(row)
    return redirect(request, "/feedback", "Feedback saved.")


@router.get("/feedback/export")
def export_log(request: Request) -> Response:
    import re
    from html import escape

    def cell(value: object) -> str:
        text = escape(" ".join(str(value or "").splitlines()))
        return re.sub(r"([\\|*_\[\]!`])", r"\\\1", text)

    lines = [
        "# Iteration log",
        "",
        "| Date | Feedback | Change | Before | After | Evidence |",
        "|---|---|---|---|---|---|",
    ]
    with request.app.state.sessions() as db:
        for row in db.scalars(
            select(Feedback)
            .where(Feedback.host == request.session["host"])
            .order_by(Feedback.created)
        ):
            fields = (
                row.created.date(),
                row.comment,
                row.change,
                row.before,
                row.after,
                row.evidence,
            )
            lines.append("| " + " | ".join(map(cell, fields)) + " |")
    return Response(
        "\n".join(lines) + "\n",
        media_type="text/markdown",
        headers={"Content-Disposition": "attachment; filename=ITERATION_LOG.md"},
    )
