# Recall.ai webhook ingestion · Phase 3.5B.2

**Synthetic only.** By default the app exposes a disabled meeting form and no signed receivers. [Development simulation](MEETING_MANAGEMENT.md) injects ephemeral OfflineHooks and an isolated mock-only operation service. Even RECALL_ENABLED=true cannot mount them. Tests inject OfflineHooks into create_app, use FastAPI TestClient with lifespan, a temporary file database, an HTTPX MockTransport and MockClient. The service cannot dispatch live HTTP requests. Run locally without credentials.

```sh
.venv/bin/python -m pytest -q tests/test_webhooks.py
.venv/bin/python -m app.streaming.simulator --scenario all
env -i .venv/bin/python -m app.integrations.recall.doctor
```

```mermaid
flowchart LR
    A[Trusted actor] --> B[Reserve operation in SQLite]
    B --> C[Mock Create Bot]
    C --> D[Bind bot to owner]
    E[Signed status and realtime POST] --> F[Bound bytes and verify]
    F --> G[Match bot and recording]
    D --> G
    G --> H[Session in RAM]
    I[Host session and CSRF] --> H
    H --> J[Commit receipt then acknowledge]
    H --> K[Closing window and durable claim]
    K --> L[Eligible CSV to mock extraction and review]
    L --> M[Explicit host approval]
    M --> N[Outbox and fake Sheet]
```

## Official v1.11 contracts and local choices

Read through Recall MCP documentation and the rendered reference pages. No workspace secrets, deliveries, bot records or meeting data were inspected.

* [Verification](https://docs.recall.ai/docs/authenticating-requests-from-recallai) and [dashboard setup](https://docs.recall.ai/docs/status-change-webhooks-setup-verification) distinguish accounts created **before 15 December 2025**. For these accounts only, inject the endpoint's own Svix signing secret as legacy_status for POST /webhooks/recall/status with svix-id, svix-timestamp and svix-signature. Newer accounts use the regional workspace verification secret with webhook-id, webhook-timestamp and webhook-signature for status. POST /webhooks/recall/realtime always uses that workspace scheme. Select explicitly, without fallback or mixed header sets. The REST key is separate. Tokyo account vintage remains unverified.
* The existing verifier checks a v1 HMAC-SHA256 over ID, dot, timestamp, dot and the unchanged bytes, using the decoded whsec_ key. Local limits are 128 KiB streamed, one header of each kind, an ASCII alphanumeric, underscore or hyphen ID up to 128 characters and at most 300 seconds clock skew either way. Verify before UTF-8 JSON parsing. Duplicate JSON keys fail. Responses have no body. 401 covers authentication, 413 size, 400 malformed or unsupported messages, 409 conflicting associations and 503 unknown or early bindings and storage errors. 204 covers accepted, duplicate, terminal and past-cutoff deliveries. Acknowledgement can mean deliberate exclusion.
* [Real-time endpoints](https://docs.recall.ai/docs/real-time-webhook-endpoints) retry network errors and non-2xx at one-second intervals up to 60 retries. Exhaustion can fail the endpoint and stop further events. No manual real-time replay. Recall documents no sends after done. [Bot status](https://docs.recall.ai/docs/bot-status-change-events) asks for 2xx within 15 seconds and describes roughly 24 hours of retries. [Webhook overview](https://docs.recall.ai/reference/webhooks-overview) lists successive Svix waits of 5 seconds, 5 minutes, 30 minutes, 2 hours, 5 hours, 10 hours and another 10 hours. Dashboard replay is separate. Do not rely on an exact deadline.
* [Svix verification](https://docs.svix.com/receiving/verifying-payloads/how-manual) describes a stable message ID across resends. MinuteMate recognises repeated IDs per channel and capture. We found no assurance of global order, gap-free reception, stable real-time IDs on all retries or a shared sequence across channels. A different delivery ID can still represent the same evidence. Missing traffic may be undetectable.
* [Bot changes](https://docs.recall.ai/docs/bot-status-change-events) carry data.bot.id and nested data.data containing code, sub_code and updated_at. Handle bot.joining_call, in_waiting_room, in_call_not_recording, recording_permission_allowed and in_call_recording under the bot prefix as information only. bot.call_ended and bot.done signal closing. bot.fatal and bot.recording_permission_denied fail closed. [Recording changes](https://docs.recall.ai/docs/recording-webhooks) include data.recording.id. Only signed recording.processing binds the first recording to an already reserved and confirmed bot. recording.done signals closing. recording.failed, recording.deleted, transcript.failed and participant_events.failed stop an open capture. Subscribe explicitly. Ignore provider metadata for ownership. This subset checks code against the event suffix and requires a timezone-aware update time. Confirm actual codes and ZDR event availability before live use.
* [Real-time payloads](https://docs.recall.ai/docs/real-time-event-payloads) supply bot and recording IDs, participant_events.join and participant_events.leave with participant ID and relative timestamp, and transcript.data with participant and words. The adapter checks relative word starts and ends. A null end stops extraction. The builder requests English finals only. Partial subscriptions remain off. No assumption of a provider utterance UUID or reliable revision number.
* [Zero Data Retention](https://docs.recall.ai/docs/zero-data-retention) requires explicit null retention on **each** recording. English recallai_streaming in prioritize_low_latency mode supports this. There is no stored recording to repair a lost stream. Metadata, downstream evidence and external processing have separate policies. See [setup](RECALL_AI_SETUP.md) for Tokyo and Oregon processing.

## Durable state and recovery

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> uncertain
    pending --> failed
    pending --> joining
    uncertain --> incomplete : operator confirms bot
    joining --> active : recording bound
    joining --> closing : early end
    active --> closing
    active --> incomplete : gap or loss
    active --> failed : provider failure
    closing --> incomplete : missing timing or loss
    closing --> finalising : cutoff and claim
    finalising --> completed : saved or empty
    finalising --> incomplete : interruption
    finalising --> failed : extraction failure
```

The captures table holds host, internal ID reused for review, provider, unique operation UUID, unique bot and recording IDs, UTC timestamps, cutoff, lifecycle, finalisation, safe failure, counters and optimistic revision. State encodes completeness. Completed means the local checks passed for received evidence. It cannot prove complete provider delivery. The capture_receipts primary key is capture, channel and delivery ID. Only receipt time is added. Neither table stores URLs, credentials, participant details, transcript hashes or speech.

Reserve once before dispatch. Same operation and host return the same internal ID even with different input. The caller must reuse that UUID. Never retry ambiguous POSTs. [Provider idempotency](https://docs.recall.ai/reference/idempotency) is time-limited. If confirmation cannot commit, retain the reservation. Startup converts abandoned pending rows to uncertain. Only after independent operator correlation may Operations.reconcile use mocked [Retrieve Bot](https://docs.recall.ai/reference/bot_retrieve) to confirm a known ID. GET alone cannot prove operation correspondence. Leave unknown outcomes unresolved. Reconciled captures stay incomplete.

One local macOS or Linux process with one ingestion worker and a local SQLite file is supported. Lifespan takes an exclusive sibling .recall.lock file lock. Never remove that file during operation, alias the database, use shared network storage or disable lifespan. One process lock serialises the session changes and receipt commit. Database uniqueness and version checks guard concurrent writes. Acknowledge after in-memory handling and commit. On transaction error discard the affected buffer. A subsequent sweep or restart marks lost buffers incomplete. Early deliveries receive 503 for provider retry without queuing content. No automatic reconstruction. A confirmed delivery gap must call Tracker.interrupt. Exhausted delivery attempts and late arrivals can remain unknown.

### Admission and storage failures

After signature verification, JSON validation and identification of a canonical bot UUID, the receiver samples the clock and registers an in-memory guard under one short lock, before dispatch to the thread pool. This is admission. Socket arrival and time spent reading the body do not count. The guard contains only the bot identifier, admission time, a monotonic expiry and a failure flag. It cannot grant ownership. No request body or speech is queued for retry.

Both manual and automatic finalisation check the same guards before reserving extraction. A matching admission strictly before cutoff blocks the claim even if processing has not started. A delayed handler uses admission time for eligibility. At or after cutoff the delivery cannot change the snapshot. This assumes a nondecreasing application clock. Only the ingestion lock can nest the admission lock. The admission lock never spans database work or a thread handoff. Unrelated bots can still finalise, subject to the existing serial database work.

A transaction failure returns 503. Even if the first SELECT fails, the tracker uses previously validated bot bindings to discard the affected live buffer immediately. A failed or cancelled admission stays guarded until a sweep commits interruption of any matching open capture. A failed interruption write leaves the protection in place for another sweep. A successful retry cannot restore discarded evidence. Restart recovery marks open sessions incomplete before accepting requests. Unknown bots and events before registration still need provider retry and cannot establish a trusted association.

A sweep treats a guard still outstanding after 30 monotonic seconds as interrupted. This bounds abandoned handoffs when the worker can run, without extending the reconciliation window. Up to 1,024 guards are held per worker. At capacity a signed request gets 503. A matching bot reuses a guard for interruption. If no slot matches, one fallback timestamp protects all open captures whose deadlines had not passed at overflow. The next successful sweep marks those captures incomplete. A database outage may delay recovery indefinitely, but cannot authorise extraction.

The worker checks about once a second. It removes terminal receipts older than 48 hours, keeps at most 10,000 accepted deliveries per capture and retains the small reservation to prevent redispatch. Terminal states never reopen even after receipt expiry. The session has its own event, byte, CSV and idle limits. A six-hour local timeout bounds unclosed meetings. Monitor captures.accepted (handled deliveries), duplicates, excluded (speech exclusions plus removals), failure, cutoff and finalisation internally. Invalid signatures and worker errors are process counters because unverified traffic cannot safely name a meeting. Keep access, proxy, body, header, trace and exception-local capture off.

## Consent, timing and finalisation

POST /captures/{key}/consent requires the existing host cookie, ownership, CSRF, participant, current join delivery ID and choice of granted, denied or withdrawn. This is a host attestation for synthetic tests. The server timestamps decisions. No webhook, participant name, host flag, attendance, bot permission or downstream approval grants eligibility. Labels are pseudonymous. Unknown and late joiners start excluded. Reused IDs and ambiguous intervals remain conservatively excluded even after a fresh grant. Withdrawal and late leave evidence can purge buffered rows. The [final-only limitation](RECALL_AI_BRIEF.md#identity-and-consent) remains. An unseen earlier partial might have started before consent even when the final seems eligible.

The consent endpoint returns an empty response with `X-Consent-Result` for the following outcomes.

| HTTP | Result | Host action |
|---|---|---|
| 204 | applied | The decision took effect. |
| 204 | unchanged | The same decision already applies. Repeating it preserves the original boundary. |
| 409 | ineffective | A new grant coincides with the join or previous decision. Wait until server time advances and retry for the same active join. |
| 409 | stale | Refresh the session and join identity. A closed session cannot be reopened. |
| 404 | invalid_participant | Check the participant identifier against the current roster. |
| 403 | unauthorised | Use the owning host session. Missing login and invalid CSRF still use the browser middleware responses. |

Do not backdate grants or assume a retry makes earlier speech eligible. A stale refusal can still purge ambiguous evidence. An applied grant does not override identity or timing exclusions.

For synthetic tests only, recording.processing.updated_at and bot.call_ended.updated_at stand in for recording origin and end using the nested status fields. Recall documents status update times. Their alignment to speech and application clocks is **unproven**. Missing or inconsistent boundaries prevent extraction. First closure starts a fixed local window of 90 seconds by default, configurable from 1 through 600. Signed evidence must be admitted before cutoff. Host decisions must reach the serialised consent check before cutoff. Repeated ends never extend it. No window guarantees delivery. Late evidence cannot retract already sent data.

The worker commits a versioned claim before the streaming cutoff callback and runs extraction outside the ingestion lock. Empty snapshots skip extraction. Eligible evidence and completed state commit together. Model call metadata can already exist if that transaction fails. An interrupted claim is uncertain and never automatically retried. On worker shutdown or restart open buffers are lost and captures become incomplete. Inspect existing review records and usage before offering a new, pre-redacted manual upload under a separate meeting ID. Explicit host approval and a separate write request remain mandatory. Never connect a real Sheet worker to a test database.

## Upgrade and later manual steps

1. Stop workers, back up the existing database using a consistent SQLite backup and check the intended DATABASE_URL. Run `.venv/bin/python -c 'from app.db import database; database()'` against the intended local database. Existing startup also runs create_all. This adds the two missing tables and indexes without replacing existing records. Verify table names and old meeting counts on a copy first. Existing conflicting table definitions require manual review. Roll back by reverting the code and leaving the additive tables intact.
2. Phase 3.5B.3 implements offline host controls. Before live use verify trusted clock alignment, pre-capture notice and permission for everyone including late joiners, gap detection, recovery controls and deletion policy. Keep capture off if any permission is unresolved. Application filtering cannot prevent Recall from first receiving speech.
3. Only after separate authorisation, confirm Tokyo workspace, account vintage, platform policies, processing locations, budgets, ZDR and spending limits. Provision REST and signing secrets separately in a server secret manager. Follow [setup](RECALL_AI_SETUP.md). Replace mock-only wiring in a reviewed future change. Use an owned HTTPS origin, disable request capture, configure the listed dashboard status subscriptions and the builder's separate real-time endpoint. Do not enable partial transcripts.
4. Before participant use, validate both platforms with authorised synthetic speech, including event shapes, ID stability, retry and failure signals, timing, speaker attribution, retention and billing. Verify incident procedures for incomplete sessions and uncertain external effects. No distributed or provider exactly-once guarantee is implied.
