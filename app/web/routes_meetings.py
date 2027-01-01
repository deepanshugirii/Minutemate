"""Host-scoped upload, review and delivery routes."""

import csv
import hashlib
import hmac
import json
import re
import secrets
from datetime import date
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from starlette.datastructures import State, UploadFile
from starlette.responses import Response

from app.config import MAX_UPLOAD_BYTES
from app.integrations.outbox import drain
from app.models import Entry, ManualSubmission, MeetingRow, Outbox, PointRow
from app.parsing.readers import read, safe_filename
from app.pipeline.runner import VERSIONS
from app.review import approved, ingest, now, request_write, review
from app.schemas import Meeting
from app.web.pages import field, page, redirect

router = APIRouter()
SAMPLE = """Ira: I will send the updated storyboard by Friday.
Nila: We agreed to use the blue cover for the launch.
Ira: Who can review the captions?
Sam: I will book the studio tomorrow."""


def lookup(db: Session, host: str, mid: str) -> MeetingRow:
    meeting = db.get(MeetingRow, mid)
    if not meeting or meeting.host != host:
        raise HTTPException(404, "Meeting unavailable")
    return meeting


def meeting_points(db: Session, mid: str) -> list[PointRow]:
    return list(db.scalars(select(PointRow).where(PointRow.meeting_id == mid)))


def queued(db: Session, mid: str) -> set[str]:
    return set(
        db.scalars(
            select(Outbox.point_id).join(PointRow).where(PointRow.meeting_id == mid)
        )
    )


def eligible(p: PointRow) -> bool:
    return (
        p.status == "needs_review"
        and not p.evidence["flags"]
        and not p.evidence["missing"]
    )


def transcript(request: Request) -> tuple[str, str, list[str]]:
    form = request.state.form
    file = form.get("file")
    text = form.get("transcript", "")
    if not isinstance(text, str):
        raise HTTPException(400, "Invalid transcript")
    name = "paste.txt"
    if isinstance(file, UploadFile) and file.filename:
        if text.strip():
            raise HTTPException(400, "Choose a file or pasted text, not both.")
        try:
            name = safe_filename(file.filename)
        except ValueError as exc:
            raise HTTPException(400, "Choose TXT, SRT, VTT or CSV.") from exc
        data = file.file.read(MAX_UPLOAD_BYTES + 1)
    else:
        data = text.encode()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "Transcript exceeds the upload limit.")
    try:
        speakers = list(dict.fromkeys(t.speaker for t in read(data, name)))
    except (UnicodeError, ValueError, csv.Error) as exc:
        raise HTTPException(
            400, "Use UTF-8 TXT, VTT, SRT or a CSV with speaker,text columns."
        ) from exc
    if not speakers:
        raise HTTPException(400, "No speaker labels found. Try Name: words.")
    return name, data.decode("utf-8-sig"), speakers


@router.get("/meetings/new")
def new(request: Request, sample: bool = False) -> Response:
    return page(
        request,
        "new",
        submission=secrets.token_hex(32),
        today=date.today(),
        versions=VERSIONS,
        sample=SAMPLE if sample else "",
    )


@router.post("/meetings/speakers")
def speakers(request: Request) -> dict:
    return {"speakers": transcript(request)[2]}


def process(state: State, meeting: Meeting, text: str, version: str) -> None:
    # Keep the source in memory for this task only. Jobs never contain transcript text.
    state.jobs.add(meeting.meeting_id)
    try:
        with state.sessions.begin() as db:
            ingest(db, meeting, text, True, version)
    except Exception:  # noqa: BLE001 - do not expose transcript-bearing exceptions
        # The model may already have run. Never release or redispatch this key.
        return
    finally:
        state.jobs.discard(meeting.meeting_id)


def reserve(request: Request, meeting: Meeting, text: str, version: str) -> str | None:
    """Only the successful inserter may schedule work. Return the prior ID on replay."""
    form = request.state.form
    tokens = form.getlist("submission")
    if (
        len(tokens) != 1
        or not isinstance(tokens[0], str)
        or not re.fullmatch("[0-9a-f]{64}", tokens[0])
    ):
        raise HTTPException(
            400, "Missing or invalid submission ID. Open a new transcript form."
        )
    # The random per-form key stays out of storage, even for excluded speakers.
    key = bytes.fromhex(tokens[0])
    token_hash = hashlib.sha256(key).hexdigest()
    upload = form.get("file")
    payload = json.dumps(
        [
            meeting.title,
            meeting.meeting_date.isoformat(),
            version,
            sorted(meeting.opted_in_speakers),
            getattr(upload, "filename", None) or None,
            text,
        ],
        ensure_ascii=False,
    ).encode()
    fingerprint = hmac.digest(key, payload, "sha256").hex()
    sessions = request.app.state.sessions
    try:
        with sessions.begin() as db:
            db.add(
                ManualSubmission(
                    token_hash=token_hash,
                    host=meeting.host_id,
                    meeting_id=meeting.meeting_id,
                    fingerprint=fingerprint,
                    version=version,
                )
            )
    except IntegrityError:
        with sessions() as db:
            previous = db.get(ManualSubmission, token_hash)
            if previous is None:
                raise
            if previous.host != meeting.host_id:
                raise PermissionError
            if not hmac.compare_digest(previous.fingerprint, fingerprint):
                raise HTTPException(
                    409,
                    "Submission already used with different details. Open a new transcript form.",
                )
            return previous.meeting_id
    return None


@router.post("/meetings/new")
def create(request: Request, tasks: BackgroundTasks) -> Response:
    name, text, detected = transcript(request)
    selected = request.state.form.getlist("speakers")
    if (
        not selected
        or not all(s in detected for s in selected)
        or request.state.form.get("consent") != "yes"
    ):
        raise PermissionError
    version = field(request, "version")
    if version not in VERSIONS:
        raise ValueError
    mid = uuid4().hex
    meeting = Meeting(
        meeting_id=mid,
        title=field(request, "title", 120),
        meeting_date=date.fromisoformat(field(request, "date")),
        host_id=request.session["host"],
        opted_in_speakers=selected,
        uploaded_at=now(),
        source_filename=name,
    )
    previous = reserve(request, meeting, text, version)
    if previous:
        return redirect(request, f"/meetings/{previous}")

    tasks.add_task(process, request.app.state, meeting, text, version)
    return redirect(request, f"/meetings/{mid}")


@router.get("/meetings/{mid}")
def status(request: Request, mid: str) -> Response:
    host = request.session["host"]
    # Snapshot activity first so a commit during the lookup cannot appear failed.
    active = mid in request.app.state.jobs
    with request.app.state.sessions() as db:
        meeting = db.get(MeetingRow, mid)
        if meeting is None:
            submission = db.scalar(
                select(ManualSubmission).where(
                    ManualSubmission.meeting_id == mid, ManualSubmission.host == host
                )
            )
            if submission is None:
                raise HTTPException(404, "Meeting unavailable")
            job = (
                "processing" if active or mid in request.app.state.jobs else "uncertain"
            )
            return page(request, "status", mid=mid, job=job, version=submission.version)
        if meeting.host != host:
            raise HTTPException(404, "Meeting unavailable")
    url = f"/meetings/{mid}/review"
    if request.headers.get("HX-Request"):
        return Response(headers={"HX-Redirect": url})
    return redirect(request, url)


@router.get("/meetings/{mid}/review")
def show(request: Request, mid: str) -> Response:
    with request.app.state.sessions() as db:
        m = lookup(db, request.session["host"], mid)
        points = meeting_points(db, mid)
        waiting = queued(db, mid)
        entries = db.scalars(select(Entry).where(Entry.host == m.host)).all()
        context = {}
        for p in points:
            quote = p.evidence["original_quote"].casefold()
            context[p.id] = [
                e
                for e in entries
                if any(
                    t.strip() and t.strip().casefold() in quote
                    for t in [e.name, *e.aliases.split(",")]
                )
            ]
        return page(
            request,
            "review",
            m=m,
            points=points,
            waiting=waiting,
            context=context,
            pending=sum(p.status == "needs_review" for p in points),
            bulk=sum(eligible(p) for p in points),
            ready=[p for p in points if approved(p) and p.id not in waiting],
            connected=request.app.state.sheets,
        )


@router.post("/meetings/{mid}/review")
def decide(request: Request, mid: str) -> Response:
    actor = request.session["host"]
    decision = field(request, "decision")
    with request.app.state.sessions.begin() as db:
        lookup(db, actor, mid)
        if decision == "bulk":
            keys = [p.id for p in meeting_points(db, mid) if eligible(p)]
            if not keys:
                raise PermissionError
            for key in keys:
                review(db, actor, key, "approve")
        else:
            key = field(request, "point_id")
            point = db.get(PointRow, key)
            if not point or point.meeting_id != mid:
                raise PermissionError
            review(
                db,
                actor,
                key,
                decision,
                edit=field(request, "edit", 5000, False),
                owner=field(request, "owner", 120, False)
                if "owner" in request.state.form
                else None,
                due=field(request, "due", 10, False)
                if "due" in request.state.form
                else None,
                confirm=request.state.form.get("confirm") == "yes",
            )
    return redirect(request, f"/meetings/{mid}/review", "Review saved.")


@router.post("/meetings/{mid}/write")
def write(request: Request, mid: str) -> Response:
    actor = request.session["host"]
    keys = request.state.form.getlist("point_id")
    with request.app.state.sessions.begin() as db:
        lookup(db, actor, mid)
        if not keys or not set(keys) <= {p.id for p in meeting_points(db, mid)}:
            raise PermissionError
        request_write(db, actor, keys)
    demo = request.app.state.simulation
    if demo:
        with demo.lock:
            count = drain(
                request.app.state.sessions, lambda: demo.sheet, meeting_id=mid
            )
        return redirect(
            request,
            f"/meetings/{mid}/review",
            f"Simulation · {count} points delivered to mock Sheets."
            if count
            else "Simulation · No new writes. Check the queue and retry when due.",
        )
    message = (
        "Saved to the outbox. The Sheets worker will sync approved points."
        if request.app.state.sheets
        else "Saved locally. Connect Google Sheets and start the worker to sync."
    )
    return redirect(request, f"/meetings/{mid}/review", message)
