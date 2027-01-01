"""Explicitly injected synthetic receivers. No environment flag enables them."""

import json
import re
from collections.abc import Callable
from contextlib import asynccontextmanager, contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from threading import Event, Thread

from fastapi import FastAPI, Request, Response
from fastapi.concurrency import run_in_threadpool
from pydantic import SecretStr
from sqlalchemy.exc import SQLAlchemyError

from app.review import now
from app.streaming.events import Consent
from app.streaming.providers.recall import verify

from .tracking import ConsentConflict, Tracker, identifier

ROOT = "/webhooks/recall/"
PATHS = {ROOT + "realtime", ROOT + "status"}


@dataclass(frozen=True)
class OfflineHooks:
    workspace: SecretStr
    legacy_status: SecretStr | None = None
    window: int = 90
    clock: Callable[[], datetime] = now


def worker(tracker: Tracker, stop: Event) -> None:
    while not stop.wait(1):
        try:
            tracker.sweep()
        except Exception:  # noqa: BLE001 - never log exceptions containing request or model data
            tracker.worker_errors += 1


@contextmanager
def exclusive_worker(app: FastAPI):
    import fcntl

    tracker = app.state.tracker
    url = app.state.sessions.kw["bind"].url
    if (
        url.get_backend_name() != "sqlite"
        or not url.database
        or url.database == ":memory:"
    ):
        raise RuntimeError("Offline ingestion requires file SQLite")
    with Path(str(Path(url.database).resolve()) + ".recall.lock").open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        tracker.recover()
        stop = Event()
        thread = Thread(target=worker, args=(tracker, stop), daemon=True)
        thread.start()
        try:
            yield
        finally:
            stop.set()
            thread.join()
            tracker.recover()


@asynccontextmanager
async def lifespan(app: FastAPI):
    with exclusive_worker(app):
        app.state.receiving = True
        try:
            yield
        finally:
            app.state.receiving = False


def unique(fields: list[tuple]) -> dict:
    result = dict(fields)
    if len(result) != len(fields):
        raise ValueError
    return result


def install(app: FastAPI, settings: OfflineHooks) -> None:
    app.state.receiving = False
    tracker = app.state.tracker = Tracker(
        app.state.sessions, settings.clock, settings.window
    )

    @app.post(ROOT + "status")
    @app.post(ROOT + "realtime")
    async def receive(request: Request) -> Response:
        if not app.state.receiving:
            return Response(status_code=503)
        channel = request.url.path.rsplit("/", 1)[1]
        legacy = channel == "status" and settings.legacy_status is not None
        prefix = "svix-" if legacy else "webhook-"
        secret = (
            settings.legacy_status if legacy else settings.workspace
        ).get_secret_value()
        body = bytearray()
        async for chunk in request.stream():
            if len(body) + len(chunk) > 131072:
                return Response(status_code=413)
            body.extend(chunk)
        raw = bytes(body)
        headers = {}
        try:
            for part in ("id", "timestamp", "signature"):
                values = request.headers.getlist(prefix + part)
                if len(values) != 1 or request.headers.getlist(
                    ("webhook-" if legacy else "svix-") + part
                ):
                    raise PermissionError
                headers["webhook-" + part] = values[0]
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", headers["webhook-id"]):
                raise PermissionError
            stamp = int(settings.clock().replace(tzinfo=UTC).timestamp())
            delivery = verify(raw, headers, secret, stamp)
        except PermissionError:
            tracker.invalid_signatures += 1
            return Response(status_code=401)
        try:
            payload = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
            bot = identifier(payload["data"]["bot"]["id"])
            with tracker.admit(bot) as ticket:
                if ticket is None:
                    return Response(status_code=503)
                code = await run_in_threadpool(
                    tracker.receive, channel, delivery, payload, ticket
                )
        except (ValueError, KeyError, TypeError, RecursionError, OverflowError):
            code = 400
        except SQLAlchemyError:
            code = 503
        return Response(status_code=code)

    @app.post("/captures/{key}/consent")
    def consent(request: Request, key: str) -> Response:
        form = request.state.form
        try:
            result = tracker.consent(
                request.session["host"],
                key,
                str(form.get("participant", "")),
                str(form.get("join", "")),
                Consent(form.get("choice")),
            )
        except ConsentConflict as exc:
            result = str(exc)
        except PermissionError:
            result = "unauthorised"
        status = {
            "applied": 204,
            "unchanged": 204,
            "stale": 409,
            "ineffective": 409,
            "invalid_participant": 404,
            "unauthorised": 403,
        }[result]
        return Response(status_code=status, headers={"X-Consent-Result": result})
