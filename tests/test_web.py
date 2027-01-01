"""Exercise browser form contracts through the real middleware and isolated SQLite."""

import re
import secrets

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.auth import LOCAL_LOGIN, MAX_BODY
from app.main import create_app
from app.models import Edit, MeetingRow, Outbox, PointRow
from app.web.routes_meetings import SAMPLE


@pytest.fixture
def web(monkeypatch):
    for name in (
        "APP_ENV",
        "DEMO_USER",
        "DEMO_PASSWORD",
        "GOOGLE_SERVICE_ACCOUNT_JSON",
        "GOOGLE_SHEET_ID",
        "SESSION_SECRET",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    with TestClient(create_app(), follow_redirects=False) as client:
        yield client


def csrf(response):
    return re.search('name="csrf" value="([^"]+)"', response.text)[1]


@pytest.fixture
def auth(web):
    token = csrf(web.get("/login"))
    result = web.post(
        "/login", data={"username": "demo", "password": LOCAL_LOGIN, "csrf": token}
    )
    assert result.status_code == 303
    fresh = csrf(web.get("/"))
    assert fresh != token
    return {"csrf": fresh}


def test_routes_locked(web):
    assert web.get("/health").json() == {"status": "ok"}
    for path, methods in web.app.openapi()["paths"].items():
        if path in ("/login", "/health"):
            continue
        for method in methods:
            result = web.request(method, path.replace("{mid}", "abc"))
            assert result.status_code == 303 and result.headers["location"] == "/login"


def test_login_limit(web):
    data = {"csrf": csrf(web.get("/login")), "username": "demo", "password": "wrong"}
    assert [web.post("/login", data=data).status_code for _ in range(6)] == [
        401
    ] * 5 + [429]


def test_secure_settings(web, monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    with pytest.raises(RuntimeError):
        create_app()
    monkeypatch.setenv("DEMO_USER", "host")
    monkeypatch.setenv("DEMO_PASSWORD", secrets.token_hex())
    monkeypatch.setenv("SESSION_SECRET", secrets.token_hex())
    with TestClient(create_app(), base_url="https://testserver") as client:
        login = client.get("/login")
        assert "Fill demo" not in login.text
        cookie = login.headers["set-cookie"].lower()
        assert all(k in cookie for k in ("secure", "httponly", "samesite=lax"))


def test_upload_guard(web, auth):
    url = "/meetings/speakers"
    assert web.post(url, data={"transcript": SAMPLE}).status_code == 403
    assert web.post(
        url, data=auth, files={"file": ("upload.csv", b"speaker,text\nLia,Hi")}
    ).json() == {"speakers": ["Lia"]}
    assert (
        web.post(url, data=auth, files={"file": ("x.txt", b"x" * MAX_BODY)}).status_code
        == 413
    )
    assert web.post(url, data=auth, files={"file": ("x.exe", b"x")}).status_code == 400
    assert web.post("/logout", data=auth).status_code == 303
    assert web.get("/").headers["location"] == "/login"


def meeting(web, auth):
    data = dict(
        **auth,
        submission=re.search(
            'name="submission" value="([^"]+)"', web.get("/meetings/new").text
        )[1],
        transcript=SAMPLE,
        title="<script>review</script>",
        date="2026-01-01",
        version="v2_optimised",
        speakers="Ira",
    )
    assert web.post("/meetings/new", data=data).status_code == 403
    data["consent"] = "yes"
    assert (
        web.post("/meetings/new", data={**data, "speakers": "Ghost"}).status_code == 403
    )
    mid = web.post("/meetings/new", data=data).headers["location"]
    review = mid + "/review"
    assert web.get(mid, headers={"HX-Request": "true"}).headers["hx-redirect"] == review
    body = web.get(review).text
    assert "book the studio" not in body and "blue cover" not in body
    assert "&lt;script&gt;review" in body
    with web.app.state.sessions() as db:
        points = db.scalars(select(PointRow)).all()
        assert len(points) == 2 and all(p.evidence["speaker"] == "Ira" for p in points)
        return mid, [p.id for p in points]


def test_review_and_delivery(web, auth):
    mid, (first, second) = meeting(web, auth)
    url = mid + "/review"
    item = dict(**auth, point_id=first)
    assert web.post(mid + "/write", data=item).status_code == 403
    assert web.post(url, data=dict(**item, decision="approve")).status_code == 403
    assert web.post(url, data=dict(**auth, decision="bulk")).status_code == 403
    assert (
        web.post(
            url, data=dict(**item, decision="edit", edit="Updated note", confirm="yes")
        ).status_code
        == 303
    )
    assert (
        web.post(
            mid + "/write", data=dict(**auth, point_id=[first, second])
        ).status_code
        == 403
    )
    with web.app.state.sessions() as db:
        assert not db.get(Outbox, first)
    assert (
        web.post(url, data=dict(**auth, point_id=second, decision="reject")).status_code
        == 303
    )
    for _ in range(2):
        assert web.post(mid + "/write", data=item).status_code == 303
    with web.app.state.sessions() as db:
        assert db.scalar(select(Edit)).after == "Updated note"
        assert db.scalar(select(MeetingRow)).all_reviewed_at
        assert db.scalars(select(Outbox.point_id)).all() == [first]
    assert "50.0%" in web.get("/dashboard").text


def test_safe_bulk_and_ownership(web, auth):
    mid, (first, second) = meeting(web, auth)
    with web.app.state.sessions.begin() as db:
        p = db.get(PointRow, first)
        p.evidence = dict(p.evidence, flags=[], missing=[], confidence=0.95)
    assert (
        web.post(mid + "/review", data=dict(**auth, decision="bulk")).status_code == 303
    )
    with web.app.state.sessions.begin() as db:
        assert db.get(PointRow, first).status == "approved"
        assert db.get(PointRow, second).status == "needs_review"
        db.scalar(select(MeetingRow)).host = "other"
    assert web.get(mid + "/review").status_code == 404
    assert (
        web.post(mid + "/write", data=dict(**auth, point_id=first)).status_code == 404
    )


def test_workspace(web, auth):
    assert "Measured with user" not in web.get("/dashboard").text
    assert web.post("/dashboard", data=dict(**auth, minutes="12")).status_code == 303
    assert "Measured with user" in web.get("/dashboard").text
    assert (
        web.post(
            "/feedback", data=dict(**auth, comment="alpha|beta", change="fix")
        ).status_code
        == 303
    )
    assert "alpha|beta" in web.get("/feedback").text
    assert r"alpha\|beta" in web.get("/feedback/export").text
    assert (
        web.post(
            "/glossary",
            data=dict(**auth, kind="Person", name="Lee", description="Lead"),
        ).status_code
        == 303
    )
    assert "Lee" in web.get("/glossary").text
    assert "Extraction version" in web.get("/meetings/new").text
    assert "Evaluations" in web.get("/evals").text
