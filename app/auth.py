"""Single-host authentication with signed cookies and per-session form tokens."""

import os
import secrets
from collections import deque
from time import monotonic

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import FastAPI, Request
from starlette.middleware.sessions import SessionMiddleware
from starlette.responses import PlainTextResponse, RedirectResponse, Response

from app.config import MAX_UPLOAD_BYTES

LOCAL_LOGIN = "minutemate"
MAX_BODY = MAX_UPLOAD_BYTES + 128 * 1024


class Login:
    def __init__(self) -> None:
        self.production = os.getenv("APP_ENV") == "production"
        self.demo = not os.getenv("DEMO_PASSWORD")
        sensitive = (
            self.production
            or os.getenv("LLM_PROVIDER", "mock") != "mock"
            or bool(os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON"))
        )
        if sensitive and (
            self.demo
            or not os.getenv("DEMO_USER")
            or len(os.getenv("SESSION_SECRET", "")) < 32
        ):
            raise RuntimeError(
                "Set DEMO_USER, DEMO_PASSWORD and a random SESSION_SECRET of at least 32 characters"
            )
        self.name = os.getenv("DEMO_USER") or "demo"
        self.hasher = PasswordHasher()
        self.digest = self.hasher.hash(os.getenv("DEMO_PASSWORD") or LOCAL_LOGIN)
        self.failures: dict[str, deque[float]] = {}

    def authenticate(self, ip: str, name: str, password: str) -> int:
        attempts = self.failures.setdefault(ip, deque())
        now = monotonic()
        while attempts and attempts[0] < now - 60:
            attempts.popleft()
        if len(attempts) >= 5:
            return 429
        attempts.append(now)
        try:
            if self.hasher.verify(self.digest, password) and name == self.name:
                attempts.clear()
                return 200
        except VerifyMismatchError:
            return 401
        return 401


def guard(app: FastAPI, signed_paths: set[str] | tuple = ()) -> None:
    login = Login()
    app.state.login = login

    @app.middleware("http")
    async def protect(request: Request, call_next) -> Response:
        path = request.url.path
        if request.method == "POST" and path in signed_paths:
            return await call_next(request)
        public = path in ("/health", "/login") or path.startswith("/static/")
        if not public and request.session.get("host") != login.name:
            if request.headers.get("HX-Request"):
                return Response(status_code=401, headers={"HX-Redirect": "/login"})
            return RedirectResponse("/login", 303)
        if path != "/health" and not path.startswith("/static/"):
            request.session.setdefault("csrf", secrets.token_hex(32))
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            # Require a bounded body before multipart parsing. Browser forms send Content-Length.
            length = request.headers.get("content-length", "")
            if (
                not length.isdecimal()
                or len(length) > 10
                or int(length) > MAX_BODY
                or "transfer-encoding" in request.headers
            ):
                return PlainTextResponse("Upload too large or length missing", 413)
            async with request.form(
                max_files=1, max_fields=1000, max_part_size=MAX_BODY
            ) as form:
                token = form.get("csrf")
                if (
                    not isinstance(token, str)
                    or not token.isascii()
                    or not token
                    or not secrets.compare_digest(
                        token, request.session.get("csrf", "")
                    )
                ):
                    return PlainTextResponse("Session expired. Reload the form.", 403)
                request.state.form = form
                response = await call_next(request)
        else:
            response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'"
        )
        return response

    app.add_middleware(
        SessionMiddleware,
        secret_key=os.getenv("SESSION_SECRET") or secrets.token_hex(32),
        session_cookie="mm_session",
        https_only=login.production,
        same_site="lax",
        max_age=28800,
    )
