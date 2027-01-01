# Web code tour

Start at `make run`. The server uses the existing extraction and approval services.

| File | Role |
|---|---|
| scripts/web_assets.py | install verifies and stores the two browser libraries locally. |
| app/main.py | create_app wires database sessions, login, health, static files, errors and routers. |
| app/auth.py | guard checks the signed host session, bounded form body and CSRF token. Login.authenticate verifies an Argon2 hash and limits failures. |
| app/web/pages.py | page passes session and provider information to autoescaped Jinja templates. |
| app/web/routes_meetings.py | transcript detects speakers. create rechecks consent and schedules process. decide and write check host and meeting membership. |
| app/review.py | ingest calls app/pipeline/runner.py and saves evidence. review records decisions and edits. request_write checks approval before queuing. |
| app/models.py and app/db.py | SQLAlchemy records persist across restarts. database returns a session factory. |
| app/integrations/outbox.py | drain rechecks approval and retries delivery in a separate worker. |
| app/web/analytics.py | metrics joins host meetings to points and uses run IDs to exclude evaluation calls. |
| app/web/routes_workspace.py | home and dashboard show host activity. evaluations reads synthetic result files. Glossary and feedback forms save host-owned records. export_log creates a Markdown download. |
| app/web/templates/ | base.html holds navigation and form helpers. login, home, new, status, review and error cover the meeting flow. dashboard, evals, glossary and feedback render workspace tools. |
| app/web/static/ | site.js handles detection, editing, search and charts. style.css adapts layouts to narrow screens. notes.svg illustrates the demo. |
| tests/test_web.py | TestClient exercises access control, upload, review, the outbox and workspace forms on isolated SQLite databases. |

## Offline streaming

Read [the active design](RECALL_AI_BRIEF.md) alongside these files.

- app/streaming/events.py defines immutable validated envelopes. Speech text is excluded from object representations.
- app/streaming/providers/recall.py verifies signed synthetic requests and maps the supported subset to presence, speech or a text-free incomplete-timing control.
- app/streaming/session.py keeps the lifecycle, membership, replay keys, consent gate and buffer under one lock. Follow receive, decide and _cutoff. _speech checks cumulative timing before _select_text applies revision priority. The frozen snapshot goes to the callback outside the lock.
- app/streaming/transcript_csv.py shares one row encoder between the preflight byte check and extraction.
- app/streaming/ingestion.py converts approved-for-processing rows to quoted in-memory CSV and calls the existing ingest function. app/observability/llm_log.py uses a context-local database override for this call.
- app/streaming/simulator.py supplies synthetic events and a mock model. tests/test_streaming.py checks the boundary through review and fake delivery.

## Recall.ai client · Phase 3.5B.1

Start with [offline setup](RECALL_AI_SETUP.md) and tests/test_recall.py. In app/integrations/recall, config.py reads exported settings, doctor.py reports safe local readiness and meeting_url.py checks a restricted meeting-link grammar. models.py builds redacted JSON and projects bot responses to IDs and status codes. client.py pins the REST destination and applies read-only retries over a caller-owned HTTPX transport. errors.py defines safe categories and uncertain creation results. Only the explicit local simulation uses the mock client from a web route.

## Phase 3.5B.2 · offline webhooks

Follow [the event flow](RECALL_WEBHOOKS.md) and tests/test_webhooks.py. In app/integrations/recall, operations.py reserves creation in Capture before mock dispatch. webhooks.py mounts only with explicit OfflineHooks and guards a single worker. tracking.py routes signed messages, serialises Session updates with Receipt inserts and claims finalisation. app/streaming/ingestion.py accepts a transaction callback to commit completion alongside review evidence. Browser guard exemptions cover only the two signed POSTs. Host consent uses normal authentication and CSRF.

## Phase 3.5B.3 · Offline management

Start with [the walkthrough](MEETING_MANAGEMENT.md) and tests/test_management.py. app/main.py checks simulation.settings and isolates the SQLite file. app/web/captures.py validates forms, projects host-owned history and reads a locked roster without speech. invite.html, capture.html, fragment.html and runs.html share the base macros. site.js handles consent response headers, timers and serial HTMX refreshes. app/integrations/recall/simulation.py advances a durable DemoRun through Operations, mock REST and signed ASGI deliveries. The normal tracker passes the title into ingestion. routes_meetings.py and review.py apply host corrections while preserving evidence. The simulation drains only the requested meeting to FakeSheet.
