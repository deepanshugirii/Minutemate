# Phase 3.5B.3 · Offline meeting management

This is a local, English-only demonstration. Live capture is unavailable. No provider credentials, tunnels, destination accounts or paid operations are required. Use synthetic data throughout.

## Start from a fresh macOS terminal

The existing virtual environment and local HTMX and Chart.js assets must be present. Run one worker with lifespan enabled. This command creates a new local directory for each run and clears inherited provider settings for the server.

```zsh
cd ~/Desktop/MinuteMate
demo_dir="$(mktemp -d)" || exit 1
echo "Demo database directory $demo_dir"
read -s "demo_password?Choose a local demo password: "
echo
test -n "$demo_password" && env -i PATH="$PATH" \
  APP_ENV=development RECALL_ENABLED=false RECALL_SIMULATION_ENABLED=true \
  LLM_PROVIDER=mock MEETING_POLL_SECONDS=4 \
  DATABASE_URL="sqlite:///$demo_dir/demo.db" \
  DEMO_USER=host DEMO_PASSWORD="$demo_password" \
  SESSION_SECRET="$(.venv/bin/python -c 'import secrets; print(secrets.token_urlsafe(48))')" \
  .venv/bin/python -m uvicorn app.main:create_app --factory \
  --host 127.0.0.1 --port 8000 --no-access-log
unset demo_password
```

Open [MinuteMate](http://127.0.0.1:8000), sign in as **host** with the chosen password and look for **Simulation mode**. Stop with Control-C. To revisit history, reuse the displayed demo directory in the command instead of allocating another one. Keep the same host. A new session secret requires another login. Do not reuse a production database or run a real outbox worker. The demo marker blocks normal application startup and real Sheets delivery against the demo database. Discard the whole temporary directory after stopping if you no longer need the synthetic evidence.

The application reads exported variables directly. Neither a dotenv file nor an MCP connection enables it. Simulation defaults off and requires explicit development mode, file SQLite, disabled Recall, mock AI and no configured Google Sheet or service account. The local demo login fallback applies if no password is configured. The existing sensitive-mode login requires DEMO_USER, DEMO_PASSWORD and a random SESSION_SECRET of at least 32 characters. Never expose the fallback login or a development listener. Polling defaults to four seconds and is bounded between two and sixty.

## Demonstrate the flow

1. From Meetings or Dashboard choose **New Meeting**. Use **Meeting Bot**, enter a synthetic title and choose **Use sample Meet link** or **Use sample Zoom link**. The examples are `https://meet.google.com/abc-defg-hij` and `https://zoom.us/j/123456789`. The browser previews the platform. The server validates the submitted link, substitutes a fixture for the mock and stores only the platform.
2. Select **Participant withdrawal**. Read the notice, attest for the synthetic participants, then **Start simulated meeting**. Click **Move to waiting room** and **Admit bot**. Neither step grants consent.
3. Grant Alice and Bob independently. Wait for each confirmed badge. Choose **Simulate discussion**, then **Withdraw** for Bob and confirm. His buffered contribution is removed. Refresh to see the same state. No raw transcript is shown.
4. Choose **Stop capture** and confirm. The meeting itself continues. Wait through the full 90-second closing window, or reopen from Meetings. A timer reaching zero cannot authorise extraction.
5. Click **Review Meeting Notes**. Verify the original evidence, edit an action's rewrite, owner or due date, check any required low-confidence confirmation and choose **Save and approve**. Review the remaining points. **Write approved points to mock Sheets** is a separate action. This uses the actual approved outbox and upsert logic. The fake worksheet lives in process memory. A written status records the past simulated delivery even after restart. Retry queued rows after backoff with the same button.
6. Return to Meetings and search by title, platform or state. **Upload Transcript** supports a separate pre-redacted upload or paste. Detect speakers, select only those who agreed, confirm and extract.

Other scenarios use the same controls. For mixed consent grant one participant and deny the other. For a late join, add Maya and record her choice before discussion. Duplicate names have distinct speaker labels. For rejoin, advance through departure and return, then inspect the new consent boundary. Interruption discards the buffer. Admission denial and insufficient credits demonstrate failures. An uncertain invitation stays reserved. For no action items grant Alice before discussion. Stopping with no eligible speech skips extraction entirely.

## Architecture

```mermaid
flowchart LR
  H[Host cookie and CSRF] --> UI[Jinja forms and HTMX]
  UI --> O[Operations reservation and DemoRun]
  O --> M[HTTPX MockTransport]
  UI --> S[Scripted simulation]
  S --> W[Signed in-process ASGI webhooks]
  W --> T[Tracker and admission guard]
  UI --> C[Host consent]
  C --> T
  T --> R[Volatile streaming session]
  R --> E[Eligible CSV and MockClient]
  E --> V[Review and verification]
  V --> A[Explicit approval and write]
  A --> F[Outbox to in-memory Sheet]
```

```mermaid
stateDiagram-v2
  [*] --> pending
  pending --> uncertain
  pending --> failed
  pending --> joining
  joining --> waiting
  waiting --> failed
  waiting --> active
  active --> incomplete
  active --> closing
  closing --> incomplete
  closing --> finalising
  finalising --> failed
  finalising --> completed
  completed --> review : eligible snapshot saved
```

Waiting is the confirmed simulation step within joining. GET /new renders the bot form. POST /captures atomically reserves the operation UUID and stores title, platform and scenario after host attestation. Identical submissions reuse the reservation. The confirmation page uses GET /captures/{key}, including a scoped HTMX fragment. POST suffixes /advance and /stop drive the next numbered step and confirmed removal. Repeated steps and stops do not dispatch again. The existing /consent POST binds a decision to participant ID and current join delivery. The client reads X-Consent-Result explicitly for 204 applied or unchanged, 409 stale or ineffective, 404 invalid participant and 403 unauthorised. A fresh server snapshot supplies the badges. Retry an ineffective grant after server time moves forward. Never backdate it. Expired sessions require sign-in.

The existing simulator supplies the opening speech. UI scenarios use manual decisions instead of the CLI script's predetermined grants. Status and final speech pass through the same signed receiver, association checks, adapter and replay protection as offline webhook tests. The 30-second admission guard and first-end 90-second cutoff remain intact. Unresolved deliveries block the finalisation claim. Extraction and completion commit together. See [webhook timing and failure handling](RECALL_WEBHOOKS.md).

## Privacy, recovery and Phase 3.5B.4

* Host attestation records the host's statement about provider permission. It cannot verify participants or substitute for separate eligibility choices. Unknown, refused and withdrawn speech is excluded. Reused identities, earlier exclusions and ambiguous intervals can keep subsequent speech excluded even after fresh consent. Withdrawal before cutoff can purge buffered speech. It cannot retract external processing, completed notes or prior writes.
* Inform everyone before capture. For late arrivals prevent provider receipt until notice and permission are established. Require a verified admission barrier or verified stop and removal before allowing a new participant to speak. Do not assume a pause capability or treat a join webhook as advance notice. If this cannot be guaranteed, keep live capture off and use pre-redacted manual input.
* As recorded in [setup](RECALL_AI_SETUP.md), Tokyo native transcription was documented as processed in Oregon, USA. Reconfirm the region and contracts before live use. Explicit null recording retention concerns recording media. It does not establish deletion of metadata, URLs, billing data, model inputs, stored review evidence or Sheet rows. No legal compliance claim is made.
* No raw stream is persisted. SQLite contains safe lifecycle state, reservations, receipts, synthetic metadata and eligible review evidence including original quotes. Keep access logging, body tracing and exception-local collection off. The duration measures recording start to stop or current server time. Simulation spends $0 externally. Provider billing may include waiting and separate transcription charges. Live cost is unavailable.
* A lost stream, worker restart or unsafe timing can leave a meeting incomplete. Preserve it. Check existing evidence before starting a separate redacted upload. Do not retry uncertain creation. Operators must independently correlate a bot before reconciliation. A failed or uncertain extraction has no automatic replay.
* Before any separately authorised trial, validate platform admission and consent controls, clock alignment, event ordering, gap detection, account signing scheme, status subscriptions, identity and withdrawal handling, retention and deletion, budget limits, incident recovery and an owned secure endpoint. Use the [remaining checklist](HUMAN_TODO.md). No live provider switch is implemented here.

## Offline checks

Run from the repository root in a fresh terminal without exported demo settings.

```zsh
.venv/bin/python -m pytest -q tests/test_management.py
.venv/bin/python -m pytest -q
.venv/bin/python -m app.streaming.simulator --scenario all
env -i .venv/bin/python -m app.integrations.recall.doctor
make lint
git diff --check
```

## Manual transcript retries and recovery

Opening Upload Transcript issues a fresh random submission ID. Keep the same form for a retry. Opening a new form deliberately allows another extraction of identical text. Do not open a new form to recover a lost response before checking Meetings and any provider usage.

After authentication, CSRF, input and consent validation, the application commits a unique reservation in the additive manual_submissions table before scheduling extraction. Startup creates this table. Existing meetings need no backfill. The reservation stores the host, meeting ID, version, a hash of the ID from the form and a keyed fingerprint of the submitted parameters. The random form ID supplies the fingerprint key. No transcript, speaker names, request body or key is saved in this table. Keep request logging disabled.

Only the inserting request can schedule extraction. Replays open the same host-owned status or review, even after a restart. Changed parameters return 409 and another host cannot reuse a reserved ID. Validation errors and rolled-back reservations start no work. Retry with the original ID if a database acknowledgement was lost.

The committed meeting and points establish completion. Active work is visible in the worker processing it. If the worker stops, extraction fails or the commit outcome is unclear, the reservation stays in place. Check status, meeting history and usage before choosing Start a new submission and reconfirming consent. A new submission may incur another charge. Never delete a reservation to trigger recovery. This prevents duplicate dispatch from form replay and cannot guarantee exactly-once processing by an external provider.
