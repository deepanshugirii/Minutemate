"""Replay the same browser request against a fresh, mock-only database."""

import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Event
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.auth import LOCAL_LOGIN
from app.llm.mock_client import MockClient
from app.main import create_app
from app.models import MeetingRow, Outbox, PointRow
from app.web import routes_meetings as routes

URL = "/meetings/new"
TEXT = "Ira: I will send the proposal by Friday.\nSam: I will book the excluded studio."


def value(response, name):
    return re.search(f'name="{name}" value="([^"]+)"', response.text)[1]


def login(web):
    token = value(web.get("/login"), "csrf")
    assert (
        web.post(
            "/login",
            data={
                "username": web.app.state.login.name,
                "password": LOCAL_LOGIN,
                "csrf": token,
            },
        ).status_code
        == 303
    )
    return value(web.get(URL), "csrf")


@pytest.fixture
def web(monkeypatch):
    for key in (
        "DEMO_USER",
        "DEMO_PASSWORD",
        "GOOGLE_SERVICE_ACCOUNT_JSON",
        "GOOGLE_SHEET_ID",
    ):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("RECALL_ENABLED", "false")
    monkeypatch.setenv("RECALL_SIMULATION_ENABLED", "false")
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    with TestClient(create_app(), follow_redirects=False) as client:
        yield client


@pytest.fixture
def form(web):
    csrf = login(web)
    return {
        "csrf": csrf,
        "submission": value(web.get(URL), "submission"),
        "title": "Synthetic",
        "date": "2027-01-01",
        "version": "v2_optimised",
        "speakers": "Ira",
        "consent": "yes",
        "transcript": TEXT,
    }


def counts(web):
    with web.app.state.sessions() as db:
        return tuple(
            len(db.scalars(select(model)).all())
            for model in (MeetingRow, PointRow, Outbox)
        )


@pytest.mark.parametrize("upload", [False, True], ids=["paste", "file"])
def test_exact_replay(web, form, upload):
    files = {"file": ("notes.txt", form.pop("transcript").encode())} if upload else {}
    req = web.build_request("POST", URL, data=form, files=files)
    req.read()
    with (
        patch.object(routes, "ingest", wraps=routes.ingest) as runs,
        patch.object(
            MockClient, "complete", autospec=True, side_effect=MockClient.complete
        ) as calls,
    ):
        first = web.send(req)
        assert first.status_code == 303
        location = first.headers["location"]
        assert counts(web) == (1, 1, 0)
        original = calls.call_count
        assert original > 0
        replay = web.send(req)
        assert replay.status_code == 303
        assert (*counts(web), runs.call_count, calls.call_count) == (
            1,
            1,
            0,
            1,
            original,
        )
        assert replay.headers["location"] == location
        for _ in range(2):
            assert web.get(location).headers["location"] == location + "/review"
        assert "excluded studio" not in web.get(location + "/review").text


@pytest.mark.parametrize("upload", [False, True], ids=["paste", "file"])
def test_concurrent_replay(web, form, upload):
    files = {"file": ("notes.txt", form.pop("transcript").encode())} if upload else {}
    started, release = Event(), Event()
    original = routes.ingest

    def hold(*args):
        started.set()
        assert release.wait(10)
        return original(*args)

    with (
        patch.object(routes, "ingest", side_effect=hold) as runs,
        patch.object(
            MockClient, "complete", autospec=True, side_effect=MockClient.complete
        ) as calls,
        ThreadPoolExecutor(max_workers=4) as pool,
    ):
        requests = [
            pool.submit(web.post, URL, data=form, files=files) for _ in range(4)
        ]
        try:
            assert started.wait(5)
            responses = as_completed(requests, timeout=5)
            finished = [next(responses) for _ in range(3)]
            locations = {r.result().headers["location"] for r in finished}
            assert len(locations) == 1
            assert "Extracting your notes" in web.get(next(iter(locations))).text
        finally:
            release.set()
        assert {r.result().headers["location"] for r in requests} == locations
        assert runs.call_count == calls.call_count == 1
        assert counts(web) == (1, 1, 0)


def test_new_intent_and_conflicts(web, form):
    assert form["submission"] != form["csrf"]
    first = web.post(URL, data=form).headers["location"]
    for changes in (
        {"title": "Other"},
        {"date": "2027-02-01"},
        {"version": "v0_rules"},
        {"speakers": "Sam"},
        {"transcript": TEXT + "!"},
    ):
        assert web.post(URL, data={**form, **changes}).status_code == 409
    assert counts(web) == (1, 1, 0)
    form["submission"] = value(web.get(URL), "submission")
    assert web.post(URL, data=form).headers["location"] != first
    assert counts(web) == (2, 2, 0)


def test_validation_before_reservation(web, form):
    from app.models import ManualSubmission

    for name, bad, status in [
        ("submission", None, 400),
        ("submission", "invalid", 400),
        ("csrf", "wrong", 403),
        ("consent", None, 403),
        ("speakers", "Ghost", 403),
        ("date", "bad", 400),
    ]:
        data = form.copy()
        if bad is None:
            del data[name]
        else:
            data[name] = bad
        assert web.post(URL, data=data).status_code == status
    with web.app.state.sessions() as db:
        assert db.scalar(select(ManualSubmission)) is None
    assert web.post(URL, data=form).status_code == 303
    with web.app.state.sessions() as db:
        row = db.scalar(select(ManualSubmission))
        assert all(
            s not in str(vars(row))
            for s in (form["submission"], form["csrf"], "proposal", "excluded studio")
        )


def test_other_host(web, form, monkeypatch):
    location = web.post(URL, data=form).headers["location"]
    monkeypatch.setenv("DEMO_USER", "other")
    with TestClient(create_app(), follow_redirects=False) as other:
        data = {**form, "csrf": login(other)}
        assert other.post(URL, data=data).status_code == 403
        assert (
            other.get(location).status_code
            == other.get(location + "/review").status_code
            == 404
        )
        assert counts(other) == (1, 1, 0)


def test_reservation_failure(web, form):
    from sqlalchemy.exc import OperationalError

    with (
        patch.object(
            web.app.state.sessions,
            "begin",
            side_effect=OperationalError(None, None, Exception()),
        ),
        patch.object(routes, "ingest") as calls,
    ):
        assert web.post(URL, data=form).status_code == 409
        calls.assert_not_called()
    assert web.post(URL, data=form).status_code == 303
    assert counts(web) == (1, 1, 0)


@pytest.mark.parametrize("after_model", [False, True])
def test_uncertain_work_never_restarted(web, form, after_model):
    original = routes.ingest

    def fail(*args):
        if after_model:
            original(*args)
        raise RuntimeError("private failure")

    with patch.object(routes, "ingest", side_effect=fail) as runs:
        location = web.post(URL, data=form).headers["location"]
        assert web.post(URL, data=form).headers["location"] == location
        assert runs.call_count == 1
        assert counts(web) == (0, 0, 0)
        with TestClient(create_app(), follow_redirects=False) as restarted:
            fresh = {**form, "csrf": login(restarted)}
            assert restarted.post(URL, data=fresh).headers["location"] == location
            body = restarted.get(location).text
            assert (
                "Extraction outcome uncertain" in body and "private failure" not in body
            )
            assert runs.call_count == 1
    form["submission"] = value(web.get(URL), "submission")
    assert web.post(URL, data=form).headers["location"] != location
    assert counts(web) == (1, 1, 0)


def test_lost_response_after_commit_preserves_review(web, form):
    location = web.post(URL, data=form).headers["location"]
    with web.app.state.sessions() as db:
        point = db.scalar(select(PointRow)).id
    data = {
        "csrf": form["csrf"],
        "point_id": point,
        "decision": "approve",
        "confirm": "yes",
    }
    assert web.post(location + "/review", data=data).status_code == 303
    assert web.post(location + "/write", data=data).status_code == 303
    with (
        TestClient(create_app(), follow_redirects=False) as restarted,
        patch.object(routes, "ingest") as ingest,
    ):
        form["csrf"] = login(restarted)
        assert restarted.post(URL, data=form).headers["location"] == location
        ingest.assert_not_called()
        assert counts(restarted) == (1, 1, 1)
        with restarted.app.state.sessions() as db:
            assert db.get(PointRow, point).status == "approved"
