"""Host-scoped projections. No speech, meeting links or external IDs in responses."""

import math
import re
from datetime import datetime
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.responses import Response

from app.integrations.recall.errors import RecallError
from app.integrations.recall.meeting_url import validate_meeting_url
from app.integrations.recall.operations import owned
from app.integrations.recall.simulation import SCENARIOS, names, next_action
from app.models import Capture, DemoRun, MeetingRow
from app.review import now
from app.web.pages import field, page, redirect

router = APIRouter()
OPEN = {"pending", "joining", "active", "closing", "finalising"}
LABELS = {
    "pending": "Preparing",
    "joining": "Joining meeting",
    "active": "Active",
    "closing": "Closing",
    "finalising": "Processing notes",
    "uncertain": "Invitation uncertain",
    "failed": "Failed",
    "incomplete": "Incomplete",
    "completed": "No eligible speech",
}
REASONS = {
    "insufficient credits": "Insufficient credits. No bot joined.",
    "bot.fatal": "Admission denied. The bot could not join.",
    "delivery gap": "Connection interrupted. Missing speech cannot be recovered.",
    "worker interrupted": "The local worker stopped and the speech buffer was lost.",
    "lost buffer": "The speech buffer was lost. Processing was withheld.",
    "extraction": "Note generation failed. Check existing reviews before uploading an eligible transcript separately.",
    "invalid evidence": "Invalid meeting information. Processing was withheld.",
    "idle": "No activity was received before the session expired.",
    "missing timing": "Recording boundaries could not be confirmed.",
}


def summary(
    row: Capture, run: DemoRun, meeting: MeetingRow | None, at: datetime
) -> dict:
    label = LABELS[row.state]
    if row.state == "joining" and run.step:
        label = "Waiting for admission"
    if row.state == "completed" and meeting:
        label = "Review complete" if meeting.all_reviewed_at else "Ready for review"
    seconds = None
    if row.started and (row.ended or row.state == "active"):
        seconds = max(0, int(((row.ended or at) - row.started).total_seconds()))
    return {
        "row": row,
        "run": run,
        "label": label,
        "duration": seconds,
        "review": bool(meeting and row.state == "completed"),
        "active": row.state in OPEN,
    }


def history(db: Session, host: str) -> list[dict]:
    query = (
        select(Capture, DemoRun, MeetingRow)
        .join(DemoRun, DemoRun.capture == Capture.id)
        .outerjoin(
            MeetingRow, (MeetingRow.id == Capture.id) & (MeetingRow.host == host)
        )
        .where(Capture.host == host)
        .order_by(Capture.created.desc())
    )
    at = now()
    return [summary(row, run, m, at) for row, run, m in db.execute(query)]


def setup(request: Request, error: str = "") -> Response:
    return page(
        request,
        "invite",
        400 if error else 200,
        operation=uuid4(),
        scenarios=SCENARIOS,
        error=error,
    )


@router.get("/new")
def new(request: Request) -> Response:
    return setup(request)


@router.post("/captures")
def create(request: Request) -> Response:
    state = request.app.state
    if not state.simulation or not state.receiving:
        raise HTTPException(409, "Live meeting integration is disabled.")
    if request.state.form.getlist("attest") != ["yes"]:
        raise PermissionError
    title = field(request, "title", 120)
    scenario = field(request, "scenario")
    if scenario not in SCENARIOS or re.search(
        r"://|zoom\.|meet\.google|pwd=", title, re.IGNORECASE
    ):
        return setup(
            request, "Choose a scenario and a title without links or passcodes."
        )
    op = UUID(field(request, "operation", 36))
    try:
        url = validate_meeting_url(field(request, "url", 2048)).get_secret_value()
    except (ValueError, RecallError):
        return setup(request, "Enter a valid Google Meet or Zoom link.")
    meet = url.startswith("https://meet.google.com/")
    # Never pass user input, even to the mock transport.
    link = (
        "https://meet.google.com/abc-defg-hij"
        if meet
        else "https://zoom.us/j/123456789"
    )
    demo = DemoRun(
        title=title, scenario=scenario, platform="Google Meet" if meet else "Zoom"
    )
    with state.simulation.lock:
        key = state.simulation.operations(scenario).create(
            request.session["host"], op, link, demo=demo
        )
    return redirect(request, f"/captures/{key}")


@router.post("/captures/{key}/advance")
@router.post("/captures/{key}/stop")
def act(request: Request, key: str) -> Response:
    state = request.app.state
    if not state.simulation or not state.receiving:
        raise PermissionError
    stop = request.url.path.endswith("/stop")
    if stop and request.state.form.get("confirm") != "yes":
        raise PermissionError
    state.simulation.act(
        request.session["host"],
        key,
        -1 if stop else int(field(request, "step", 3)),
        stop,
    )
    return redirect(request, f"/captures/{key}")


@router.get("/captures/{key}")
def manage(request: Request, key: str) -> Response:
    state = request.app.state
    if not state.simulation or not re.fullmatch("[0-9a-f]{32}", key):
        raise HTTPException(404, "Meeting unavailable")
    host = request.session["host"]
    tracker = state.tracker
    people = []
    with tracker.lock, state.sessions() as db:
        row = owned(db, host, key)
        run = db.get(DemoRun, key)
        if not run:
            raise PermissionError
        at = tracker.clock()
        meeting = (
            db.scalar(
                select(MeetingRow).where(MeetingRow.host == host, MeetingRow.id == key)
            )
            if row.state == "completed"
            else None
        )
        view = summary(row, run, meeting, at)
        stream = tracker.streams.get(key)
        remaining = (
            max(0, math.ceil((row.cutoff - at).total_seconds())) if row.cutoff else None
        )
        if stream:
            with stream.lock:
                for pid, m in stream.members.items():
                    people.append(
                        {
                            "pid": pid,
                            "name": names(run.scenario).get(pid, "Participant"),
                            "label": m.label,
                            "join": m.join,
                            "choice": m.consent.value,
                            "left": m.left is not None,
                            "blocked": pid in stream.uncertain_ids,
                        }
                    )
    return page(
        request,
        "capture",
        fragment=request.headers.get("HX-Request") == "true",
        people=people,
        remaining=remaining,
        action=next_action(row, run),
        scenario=SCENARIOS[run.scenario],
        granted=sum(p["choice"] == "granted" for p in people),
        awaiting=sum(p["choice"] == "unknown" for p in people),
        excluded=sum(
            p["choice"] != "granted" or p["blocked"] or p["left"] for p in people
        ),
        reason=REASONS.get(
            row.failure,
            "Processing could not be verified. Check prior reviews before starting a separate upload.",
        ),
        poll=state.poll,
        **view,
    )
