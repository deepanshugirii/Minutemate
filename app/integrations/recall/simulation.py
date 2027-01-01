"""Local host-driven scenarios. Only mock REST and in-process ASGI transports."""

import asyncio
import base64
import hmac
import json
import os
import secrets
from datetime import UTC
from threading import Lock
from uuid import UUID, uuid4

import httpx
from fastapi import FastAPI
from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from app.models import Base, Capture, DemoRun, DemoWorkspace
from app.streaming.simulator import opening_line

from .config import RecallConfig
from .errors import RecallError
from .operations import Operations, owned
from .webhooks import ROOT, OfflineHooks

SCENARIOS = {
    "normal": "English project stand-up",
    "mixed": "Mixed consent",
    "late": "Late joiner",
    "withdraw": "Participant withdrawal",
    "names": "Duplicate names",
    "rejoin": "Leave and rejoin",
    "interrupt": "Connection interruption",
    "permission": "Admission denied",
    "credits": "Insufficient credits",
    "social": "No action items",
    "uncertain": "Uncertain invitation",
}


def settings() -> OfflineHooks | None:
    flag = os.getenv("RECALL_SIMULATION_ENABLED", "false").lower()
    if flag == "false":
        return None
    if (
        flag != "true"
        or os.getenv("APP_ENV") != "development"
        or os.getenv("RECALL_ENABLED", "false").lower() != "false"
        or os.getenv("LLM_PROVIDER", "mock") != "mock"
        or os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON")
        or os.getenv("GOOGLE_SHEET_ID")
        or not os.getenv("DATABASE_URL", "").startswith("sqlite:///")
    ):
        raise RuntimeError(
            "Simulation requires isolated development SQLite, mock AI and disabled live integrations"
        )
    key = base64.b64encode(secrets.token_bytes(32)).decode()
    return OfflineHooks(SecretStr("whsec_" + key))


def isolate(factory: sessionmaker, simulation: bool) -> None:
    """Never consume an operator's jobs or recover live buffers in demo mode."""
    with factory.begin() as db:
        marked = db.get(DemoWorkspace, 1) is not None
        if marked and not simulation:
            raise RuntimeError("This database is reserved for simulation")
        if simulation and not marked:
            if any(
                db.scalar(select(1).select_from(table).limit(1))
                for table in Base.metadata.sorted_tables
            ):
                raise RuntimeError("Choose an empty SQLite file for simulation")
            db.add(DemoWorkspace(id=1))


def names(scenario: str) -> dict[str, str]:
    return {"1": "Alice", "2": "Alice" if scenario == "names" else "Bob", "3": "Maya"}


def next_action(row: Capture, run: DemoRun) -> str:
    if run.stop:
        return ""
    if row.state == "joining":
        if not run.step:
            return "Move to waiting room"
        return "Simulate denial" if run.scenario == "permission" else "Admit bot"
    if row.state != "active":
        return ""
    if run.scenario == "interrupt":
        return "Interrupt connection"
    if run.step == 2:
        if run.scenario == "late":
            return "Add late participant"
        if run.scenario == "rejoin":
            return "Simulate departure"
    if run.scenario == "rejoin" and run.step == 3:
        return "Rejoin participant"
    return (
        "Simulate discussion"
        if run.step < ({"late": 4, "rejoin": 5}.get(run.scenario, 3))
        else ""
    )


class FakeSheet:
    def __init__(self) -> None:
        self.rows = []

    def get_all_values(self) -> list[list]:
        return self.rows.copy()

    def batch_update(self, data: list[dict], *, raw: bool) -> None:
        for update in data:
            index = int(update["range"].split(":")[0][1:]) - 1
            self.rows[index : index + 1] = update["values"]


class Simulation:
    def __init__(self, app: FastAPI, hooks: OfflineHooks):
        self.app = app
        self.hooks = hooks
        self.factory = app.state.sessions
        self.lock = Lock()
        self.sheet = FakeSheet()

    def operations(self, scenario: str) -> Operations:
        def respond(request: httpx.Request) -> httpx.Response:
            if request.url.path.endswith("/leave_call/"):
                return httpx.Response(
                    200,
                    json={"id": request.url.path.split("/")[-3], "status_changes": []},
                )
            if scenario == "credits":
                return httpx.Response(402)
            if scenario == "uncertain":
                raise httpx.ReadTimeout("Simulated timeout")
            return httpx.Response(201, json={"id": str(uuid4()), "status_changes": []})

        config = RecallConfig(
            enabled=True,
            api_key=SecretStr("synthetic-only"),
            verification_secret=self.hooks.workspace,
            public_base_url="https://offline.example.org",
        )
        return Operations(
            self.factory, config, httpx.MockTransport(respond), self.hooks.clock
        )

    async def send(
        self, row: Capture, event: str, pid: int = 0, line: str = ""
    ) -> None:
        at = self.hooks.clock()
        data = {"bot": {"id": row.bot}}
        if pid:
            channel = "realtime"
            offset = (at - row.started).total_seconds()
            inner = {"participant": {"id": pid, "name": "Speaker"}}
            if line:
                await asyncio.sleep(0.05)
                end = (self.hooks.clock() - row.started).total_seconds()
                inner["words"] = [
                    {
                        "text": line,
                        "start_timestamp": {"relative": offset},
                        "end_timestamp": {"relative": end},
                    }
                ]
            else:
                inner["timestamp"] = {"relative": offset}
        else:
            channel = "status"
            inner = {"code": event.split(".")[1], "updated_at": at.isoformat() + "Z"}
        if not event.startswith("bot."):
            data["recording"] = {"id": row.recording or str(uuid4())}
        data["data"] = inner
        raw = json.dumps({"event": event, "data": data}).encode()
        delivery = uuid4().hex
        stamp = int(at.replace(tzinfo=UTC).timestamp())
        key = base64.b64decode(self.hooks.workspace.get_secret_value()[6:])
        signature = hmac.digest(key, f"{delivery}.{stamp}.".encode() + raw, "sha256")
        headers = {
            "webhook-id": delivery,
            "webhook-timestamp": str(stamp),
            "webhook-signature": "v1," + base64.b64encode(signature).decode(),
        }
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=self.app), base_url="http://offline"
        ) as client:
            response = await client.post(ROOT + channel, headers=headers, content=raw)
            response.raise_for_status()

    async def advance(self, row: Capture, run: DemoRun) -> None:
        scenario = run.scenario
        if run.step == 0:
            await self.send(row, "bot.in_waiting_room")
        elif run.step == 1:
            if scenario == "permission":
                await self.send(row, "bot.fatal")
                return
            await self.send(row, "recording.processing")
            with self.factory() as db:
                row = owned(db, row.host, row.id)
            for pid in (1, 2):
                await self.send(row, "participant_events.join", pid)
        elif scenario == "interrupt":
            self.app.state.tracker.interrupt(row.id)
        elif scenario == "late" and run.step == 2:
            await self.send(row, "participant_events.join", 3)
        elif scenario == "rejoin" and run.step in (2, 3):
            await self.send(
                row,
                "participant_events.leave"
                if run.step == 2
                else "participant_events.join",
                2,
            )
        else:
            await self.send(row, "transcript.data", 1, opening_line(scenario))
            if scenario != "social":
                await self.send(
                    row,
                    "transcript.data",
                    2,
                    "We agreed to use the blue cover for the launch.",
                )
                await self.send(
                    row, "transcript.data", 1, "Who will review the captions?"
                )
                if scenario == "late":
                    await self.send(
                        row, "transcript.data", 3, "I will book the studio tomorrow."
                    )

    def act(self, host: str, key: str, step: int, stop: bool) -> None:
        with self.lock:
            with self.factory.begin() as db:
                row = owned(db, host, key)
                run = db.get(DemoRun, key)
                if not run:
                    raise PermissionError
                if run.stop or row.state not in ("joining", "active"):
                    return
                if stop:
                    run.stop = "requested"
                elif step != run.step or not next_action(row, run):
                    return
            try:
                if stop:
                    self.operations(run.scenario).client.leave_call(UUID(row.bot))
                    asyncio.run(self.send(row, "bot.call_ended"))
                else:
                    asyncio.run(self.advance(row, run))
                with self.factory.begin() as db:
                    current = db.get(DemoRun, key)
                    if stop:
                        current.stop = "confirmed"
                    else:
                        current.step += 1
            except (httpx.HTTPError, RecallError, SQLAlchemyError):
                self.app.state.tracker.interrupt(key)
                if stop:
                    with self.factory.begin() as db:
                        db.get(DemoRun, key).stop = "uncertain"
