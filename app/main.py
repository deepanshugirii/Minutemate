"""App factory so tests and local demos can use isolated databases."""

import os
import secrets

from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import SQLAlchemyError
from starlette.responses import Response

from app.auth import guard
from app.db import database
from app.integrations.recall import simulation, webhooks
from app.web import captures, routes_meetings, routes_workspace
from app.web.pages import ROOT, page, redirect


def create_app(*, offline_hooks: webhooks.OfflineHooks | None = None) -> FastAPI:
    demo = simulation.settings()
    if demo and offline_hooks:
        raise RuntimeError("Choose one offline receiver configuration")
    offline_hooks = demo or offline_hooks
    app = FastAPI(
        lifespan=webhooks.lifespan if offline_hooks else None,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    guard(app, webhooks.PATHS if offline_hooks else ())
    app.state.sessions = database()
    simulation.isolate(app.state.sessions, bool(demo))
    if offline_hooks:
        webhooks.install(app, offline_hooks)
    app.state.provider = os.getenv("LLM_PROVIDER", "mock")
    app.state.simulation = simulation.Simulation(app, demo) if demo else None
    app.state.poll = min(60, max(2, int(os.getenv("MEETING_POLL_SECONDS", "4"))))
    app.include_router(captures.router)
    app.state.jobs = set()
    app.state.sheets = bool(
        os.getenv("GOOGLE_SHEET_ID") and os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON")
    )
    app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
    app.include_router(routes_meetings.router)
    app.include_router(routes_workspace.router)

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.get("/login")
    def login(request: Request) -> Response:
        return page(request, "login")

    @app.post("/login")
    async def sign_in(request: Request) -> Response:
        form = request.state.form
        status = await run_in_threadpool(
            app.state.login.authenticate,
            request.client.host if request.client else "unknown",
            str(form.get("username", "")),
            str(form.get("password", "")),
        )
        if status != 200:
            message = (
                "Too many attempts. Wait a minute."
                if status == 429
                else "Check your username and password."
            )
            return page(request, "login", status, error=message)
        request.session.clear()
        request.session.update(host=app.state.login.name, csrf=secrets.token_hex(32))
        return redirect(request, "/")

    @app.post("/logout")
    def logout(request: Request) -> Response:
        request.session.clear()
        return redirect(request, "/login")

    @app.exception_handler(ValueError)
    async def invalid(request: Request, exc: ValueError) -> Response:
        return page(
            request,
            "error",
            400,
            message="Check your input and try again. Use UTF-8, a supported file type and a valid date.",
        )

    @app.exception_handler(PermissionError)
    async def forbidden(request: Request, exc: PermissionError) -> Response:
        return page(
            request,
            "error",
            403,
            message="This action needs permission or explicit confirmation.",
        )

    @app.exception_handler(SQLAlchemyError)
    async def conflict(request: Request, exc: SQLAlchemyError) -> Response:
        return page(
            request,
            "error",
            409,
            message="Could not save this change. Refresh and retry.",
        )

    return app
