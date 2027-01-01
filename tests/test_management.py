"""Full offline host interactions with SQLite, signed ASGI deliveries and fake Sheets."""

import re
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.auth import LOCAL_LOGIN
from app.integrations.recall import tracking
from app.main import create_app
from app.models import Capture, Edit, MeetingRow, PointRow

MEET = "https://meet.google.com/xyz-abcd-efg"
ZOOM = "https://zoom.us/j/123456789?pwd=HiddenPassword"
HX = {"HX-Request": "true"}


def value(body, name):
    return re.search(f'name="{name}" value="([^"]+)"', body)[1]


@pytest.fixture
def config(monkeypatch):
    for key in (
        "DEMO_USER",
        "DEMO_PASSWORD",
        "GOOGLE_SERVICE_ACCOUNT_JSON",
        "GOOGLE_SHEET_ID",
    ):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("RECALL_ENABLED", "false")
    monkeypatch.setenv("RECALL_SIMULATION_ENABLED", "true")
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    return monkeypatch


def login(client):
    csrf = value(client.get("/login").text, "csrf")
    assert (
        client.post(
            "/login", data={"csrf": csrf, "username": "demo", "password": LOCAL_LOGIN}
        ).status_code
        == 303
    )
    return value(client.get("/").text, "csrf")


class Demo:
    def __init__(self, client):
        self.web = client
        self.state = client.app.state
        self.csrf = login(client)
        self.data = {
            "csrf": self.csrf,
            "title": "Atlas <script>",
            "scenario": "normal",
            "operation": value(client.get("/new").text, "operation"),
            "attest": "yes",
            "url": ZOOM,
        }

    def create(self, scenario="normal"):
        self.data["scenario"] = scenario
        result = self.web.post("/captures", data=self.data)
        assert result.status_code == 303
        self.url = result.headers["location"]
        self.key = self.url.split("/")[-1]
        self.mid = "/meetings/" + self.key
        self.step = 0
        return self.url

    def get(self, hx=False):
        result = self.web.get(self.url, headers=HX if hx else {})
        assert result.status_code == 200
        return result.text

    def post(self, path, **data):
        return self.web.post(self.url + path, data={"csrf": self.csrf, **data})

    def advance(self):
        assert self.post("/advance", step=self.step).status_code == 303
        self.step += 1

    def active(self, scenario="normal"):
        self.create(scenario)
        assert "Joining meeting" in self.get()
        self.advance()
        assert "Waiting for admission" in self.get(True)
        self.advance()
        assert self.get().count("Awaiting consent") == 2

    def join(self, pid):
        return self.state.tracker.streams[self.key].members[str(pid)].join

    def decide(self, pid, choice, join=None):
        r = self.post(
            "/consent", participant=pid, join=join or self.join(pid), choice=choice
        )
        return r.status_code, r.headers["X-Consent-Result"]

    def row(self):
        with self.state.sessions() as db:
            return db.get(Capture, self.key)

    def stop(self):
        assert self.post("/stop", confirm="yes").status_code == 303

    def finish(self):
        self.stop()
        cutoff = self.row().cutoff
        assert "Reconciliation" in self.get()
        self.stop()
        assert self.row().cutoff == cutoff
        tracker = self.state.tracker
        tracker.clock = lambda: cutoff
        tracker.finalise(self.key)
        tracker.finalise(self.key)


@pytest.fixture
def demo(config):
    with TestClient(create_app(), follow_redirects=False) as web:
        yield Demo(web)


@pytest.mark.parametrize(
    ("key", "setting"),
    [
        ("APP_ENV", "production"),
        ("APP_ENV", ""),
        ("RECALL_ENABLED", "true"),
        ("LLM_PROVIDER", "gemini"),
        ("GOOGLE_SHEET_ID", "configured"),
        ("RECALL_SIMULATION_ENABLED", "maybe"),
    ],
)
def test_conflicts(config, key, setting):
    config.setenv(key, setting)
    with pytest.raises(RuntimeError):
        create_app()


def test_disabled(config):
    config.delenv("RECALL_SIMULATION_ENABLED")
    with TestClient(create_app(), follow_redirects=False) as web:
        token = login(web)
        assert "currently disabled" in web.get("/new").text
        assert web.post("/captures", data={"csrf": token}).status_code == 409
        assert web.get("/captures/invalid").status_code == 404


@pytest.mark.parametrize(("url", "platform"), [(MEET, "Google Meet"), (ZOOM, "Zoom")])
def test_invite(demo, url, platform, caplog):
    demo.data["url"] = url
    key = demo.create()
    assert key == demo.create("credits")
    assert demo.row().state == "joining"
    for body in [
        demo.get(),
        demo.get(True),
        demo.web.get("/").text,
        demo.web.get("/dashboard").text,
    ]:
        assert "Atlas &lt;script&gt;" in body and platform in body
        assert url not in body
    assert "HiddenPassword" not in caplog.text
    with demo.state.sessions() as db:
        assert len(db.scalars(select(Capture)).all()) == 1
        assert "HiddenPassword" not in str(vars(demo.row()))


@pytest.mark.parametrize(
    ("field", "bad", "status"),
    [
        ("attest", "", 403),
        ("csrf", "bad", 403),
        ("url", "https://example.org/?pwd=HiddenPassword", 400),
        ("title", ZOOM, 400),
        ("scenario", "bogus", 400),
        ("operation", "bad", 400),
    ],
)
def test_invalid(demo, field, bad, status):
    demo.data[field] = bad
    result = demo.web.post("/captures", data=demo.data)
    assert result.status_code == status
    assert "HiddenPassword" not in result.text
    with demo.state.sessions() as db:
        assert not db.scalar(select(Capture))


@pytest.mark.parametrize(
    ("scenario", "steps", "text"),
    [
        ("credits", 0, "Insufficient credits"),
        ("uncertain", 0, "Do not invite"),
        ("permission", 2, "Admission denied"),
        ("interrupt", 3, "Connection interrupted"),
    ],
)
def test_attention(demo, scenario, steps, text):
    demo.create(scenario)
    for _ in range(steps):
        demo.advance()
    assert text in demo.get()
    assert 'data-active="0"' in demo.get(True)
    assert "Review Meeting Notes" not in demo.get()
    assert "pre-redacted" in demo.get()


def test_owner_and_expiry(demo):
    demo.active()
    web = demo.web
    assert web.get("/captures/bad").status_code == 404
    assert web.post(demo.url + "/stop", data={"csrf": "wrong"}).status_code == 403
    assert demo.post("/stop").status_code == 403
    with demo.state.sessions.begin() as db:
        db.get(Capture, demo.key).host = "other"
    for headers in ({}, HX):
        assert web.get(demo.url, headers=headers).status_code == 403
    for url in ("/", "/dashboard"):
        assert "Atlas" not in web.get(url).text
    assert demo.post("/stop", confirm="yes").status_code == 403
    assert demo.post("/advance", step=2).status_code == 403
    assert demo.decide(1, "granted") == (403, "unauthorised")
    web.cookies.clear()
    assert web.get(demo.url, headers=HX).headers["HX-Redirect"] == "/login"
    assert web.get("/new").headers["location"] == "/login"
    assert demo.post("/stop", confirm="yes").headers["location"] == "/login"


def test_decisions(demo):
    demo.active("names")
    assert demo.get().count("Alice · Speaker") == 2
    assert demo.decide(99, "granted", "missing") == (404, "invalid_participant")
    tracker = demo.state.tracker
    before = tracker.clock
    member = tracker.streams[demo.key].members["1"]
    at = demo.row().started + timedelta(microseconds=member.changed)
    tracker.clock = lambda: at
    assert demo.decide(1, "granted") == (409, "ineffective")
    tracker.clock = before
    assert demo.decide(1, "granted") == (204, "applied")
    assert demo.decide(1, "granted") == (204, "unchanged")
    assert demo.decide(2, "denied") == (204, "applied")
    assert "Denied" in demo.get(True)


def test_rejoin(demo):
    demo.active("rejoin")
    old = demo.join(2)
    demo.decide(2, "granted")
    demo.advance()
    assert "Left" in demo.get() and old not in demo.get()
    demo.advance()
    assert demo.join(2) != old
    assert demo.decide(2, "granted", old) == (409, "stale")
    assert demo.get().count("Awaiting consent") == 2
    assert demo.decide(2, "granted") == (204, "applied")
    assert "stays excluded" in demo.get(True)


def test_late(demo):
    demo.active("late")
    demo.advance()
    assert "Maya" in demo.get() and demo.get().count("Awaiting consent") == 3
    assert demo.decide(3, "granted") == (204, "applied")
    demo.advance()
    demo.finish()
    assert "book the studio" in demo.web.get(demo.mid + "/review").text


@pytest.mark.parametrize("scenario", ["normal", "social"])
def test_empty(demo, scenario):
    demo.active(scenario)
    if scenario == "social":
        demo.decide(1, "granted")
    demo.advance()
    demo.finish()
    if scenario == "social":
        assert "No points found" in demo.web.get(demo.mid + "/review").text
    else:
        assert "No eligible speech" in demo.get()
        assert "Review Meeting Notes" not in demo.get()


def test_withdraw_to_delivery(demo, caplog):
    demo.active("withdraw")
    for pid in (1, 2):
        demo.decide(pid, "granted")
    demo.advance()
    assert demo.decide(2, "withdrawn") == (204, "applied")
    assert "Withdrawn" in demo.get()
    canary = "blue cover"
    for body in (demo.get(), demo.get(True)):
        assert canary not in body and "proposal" not in body
    demo.finish()
    assert "Review Meeting Notes" in demo.get(True)
    review = demo.mid + "/review"
    assert canary not in demo.web.get(review).text
    with demo.state.sessions() as db:
        assert db.get(MeetingRow, demo.key).details["title"] == "Atlas <script>"
        points = db.scalars(select(PointRow)).all()
        point = next(p for p in points if p.evidence["type"] == "action")
    data = {"csrf": demo.csrf, "point_id": point.id}
    write = demo.mid + "/write"
    assert demo.web.post(write, data=data).status_code == 403
    assert not demo.state.simulation.sheet.rows
    assert (
        demo.web.post(
            review,
            data={
                **data,
                "decision": "edit",
                "edit": "Send proposal",
                "owner": "Alice",
                "due": "2027-01-08",
                "confirm": "yes",
            },
        ).status_code
        == 303
    )
    with demo.state.sessions() as db:
        assert db.get(Edit, point.id).after == "Send proposal"
    for _ in range(2):
        assert demo.web.post(write, data=data).status_code == 303
    rows = demo.state.simulation.sheet.rows
    assert len(rows) == 2 and rows[1][5:8] == ["Send proposal", "Alice", "2027-01-08"]
    assert canary not in str(rows) + caplog.text


def test_pending_admission(demo):
    demo.active()
    tracker = demo.state.tracker
    with tracker.admit(demo.row().bot):
        demo.stop()
        cutoff = demo.row().cutoff
        tracker.clock = lambda: cutoff
        tracker.finalise(demo.key)
        assert (
            demo.row().state == "closing" and "Review Meeting Notes" not in demo.get()
        )
    tracker.finalise(demo.key)
    assert demo.row().state == "completed"


def test_extraction_failure(demo, monkeypatch):
    demo.active("mixed")
    demo.decide(1, "granted")
    demo.decide(2, "denied")
    demo.advance()

    def fail(*args, **kwargs):
        assert "Processing notes" in demo.get(True)
        raise RuntimeError("synthetic failure")

    monkeypatch.setattr(tracking, "extract", fail)
    demo.finish()
    assert demo.row().state == "failed"
    assert "pre-redacted" in demo.get()


def test_simulation_database_cannot_switch_to_real_services(demo, config):
    from app.integrations.outbox import drain

    with pytest.raises(RuntimeError, match="real Sheets"):
        drain(demo.state.sessions)
    config.setenv("RECALL_SIMULATION_ENABLED", "false")
    with pytest.raises(RuntimeError, match="reserved"):
        create_app()


def test_existing_data_protected(config):
    config.setenv("RECALL_SIMULATION_ENABLED", "false")
    state = create_app().state
    with state.sessions.begin() as db:
        db.add(
            MeetingRow(
                id="old", host="owner", details={}, version="mock", fallback=False
            )
        )
    config.setenv("RECALL_SIMULATION_ENABLED", "true")
    with pytest.raises(RuntimeError, match="empty SQLite"):
        create_app()
    with state.sessions() as db:
        assert db.get(MeetingRow, "old").host == "owner"
