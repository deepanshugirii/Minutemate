# Recall.ai setup · Phase 3.5B.1

**Offline only.** MinuteMate now has a provider client with mocked contract tests. The [development simulation](MEETING_MANAGEMENT.md) invokes it exclusively with MockTransport. Phase 3.5B.2 adds [synthetic receivers](RECALL_WEBHOOKS.md) through explicit test injection only. There is no automatic capture, live meeting UI or live verification. Leave Recall disabled. Host review, explicit approval and the Sheets outbox remain unchanged.

Recall MCP authenticated to **MinuteMate Demo**, **Asia Pacific (Tokyo)**, `ap-northeast-1`. MCP lets the development assistant inspect workspace metadata and documentation. It does not provision the application's REST or webhook credentials. The contracts below come from Recall's v1.11 docs. Workspace entitlements, credits, actual billing, meeting access and delivery remain untested.

## Run offline

After project setup, from the repository root, run

```sh
.venv/bin/python -m app.integrations.recall.doctor
.venv/bin/python -m pytest -q tests/test_recall.py
```

The doctor checks local format and presence only. It does no DNS lookup, authentication or connectivity check. A locally ready result does not prove ownership or reachability of a callback domain. The app reads exported variables on demand and does not load dotenv files. Real .env files are ignored. Keep .env.example empty of secrets.

| Variable | Default | Purpose |
|---|---|---|
| RECALL_ENABLED | false | Only true allows client construction. No automatic join. |
| RECALL_REGION | ap-northeast-1 | Only Tokyo. The REST origin is a constant. |
| RECALL_API_KEY | empty | Outbound REST authentication only |
| RECALL_WORKSPACE_VERIFICATION_SECRET | empty | Separate whsec_ secret for future inbound signature verification |
| RECALL_BOT_NAME | MinuteMate | Printable ASCII display name. Authenticated Meet bots may show their account name. |
| RECALL_TRANSCRIPTION_LANGUAGE | en | English only |
| RECALL_TRANSCRIPTION_MODE | prioritize_low_latency | Required for the chosen zero-retention mode |
| RECALL_PUBLIC_BASE_URL | empty | Operator-controlled lowercase HTTPS DNS origin without credentials, port, path, query or fragment |

### Mock example

Use the synthetic configuration in tests/test_recall.py inside that test module. The caller owns and closes the transport. The client requires explicit injection and has no network default.

```python
with httpx.MockTransport(lambda request: httpx.Response(201, json=SUCCESS)) as transport:
    bot = RecallClient(CONFIG, transport).create_bot(MEET, operation_id=OP)
    assert bot.id == BOT
```

The pure builder returns redacted request bytes. The HTTP body necessarily contains the meeting URL, possibly including a passcode. Never log raw requests, response bodies, local variables, headers or decoded secrets. Keep these objects out of templates and diagnostics.

### Transport logging and diagnostics

Configure HTTPX, HTTP Core and HPACK at WARNING or higher before constructing clients. Keep header, body, exception-local and wire capture off in proxies, tracing and error reporting. The synchronous client installs persistent filters on the known library loggers. They suppress transport records only in the current Recall exchange, even at DEBUG. Application diagnostics retain method, attempt and failure category or a generic parser rejection. Other requests keep their logging settings.

Use trusted synchronous transports. Filters cannot cover arbitrary custom loggers, separate worker threads or external instrumentation. Review logger names and rerun the in-memory DEBUG regression when changing transports, dependencies or logging configuration. Future metrics should use allowlisted categories and aggregate counts only.

## Official contracts and local limits

[Regions](https://docs.recall.ai/docs/regions) and [authentication](https://docs.recall.ai/reference/authentication) specify the Tokyo base `https://ap-northeast-1.recall.ai` and the Authorization header. This client uses `Token <REST key>`. Recall also accepts the bare key. The callback origin cannot override the API host. The client makes single transport calls without following redirects or reading proxy settings. Use only trusted transports with internal retries disabled.

| Operation | HTTP contract | Documented base requests/min/workspace |
|---|---|---|
| [Create](https://docs.recall.ai/reference/bot_create) | POST /api/v1/bot/ → 201 | 120 |
| [Retrieve](https://docs.recall.ai/reference/bot_retrieve) | GET /api/v1/bot/{id}/ → 200 | 300 |
| [Leave](https://docs.recall.ai/reference/bot_leave_call_create) | POST /api/v1/bot/{id}/leave_call/ → 200, irreversible | 300 |
| [Cancel](https://docs.recall.ai/reference/bot_destroy) | DELETE /api/v1/bot/{id}/ → 204, scheduled before dispatch only | 300 |

The builder targets an immediate bot. Cancellation accepts an existing scheduled bot UUID. No scheduling workflow is included. The client returns a nonzero, hyphenated UUID and ordered [lifecycle codes](https://docs.recall.ai/docs/bot-status-change-events). A well-formed unfamiliar code becomes `unknown` and cannot establish permission or completion. Empty history is allowed. A malformed entry invalidates the entire response. A successful create does not imply admission or recording permission.

**MinuteMate URL policy.** Accept a subset of [Recall meeting URLs](https://docs.recall.ai/docs/meeting-urls), up to 2,048 characters. Use lowercase HTTPS and exact paths. Meet accepts `https://meet.google.com/abc-defg-hij` with lowercase letters. Zoom accepts `https://zoom.us/j/123456789` or zoom.com with at most one DNS label before the domain, a 9–11 digit ID and an optional single nonempty pwd query value preserved verbatim. No extra query fields, fragments, embedded credentials, ports, redirect links, webinars, start links or personal aliases. No URL fetch. Local syntax checks cannot prove a meeting exists.

### Sanitised Create Bot example

```json
{
  "meeting_url": "https://meet.google.com/abc-defg-hij",
  "bot_name": "MinuteMate",
  "recording_config": {
    "retention": null,
    "video_mixed_mp4": null,
    "meeting_metadata": null,
    "participant_events": {},
    "transcript": {"provider": {"recallai_streaming": {
      "mode": "prioritize_low_latency", "language_code": "en"
    }}},
    "realtime_endpoints": [{
      "type": "webhook",
      "url": "https://hooks.example.org/webhooks/recall/realtime",
      "events": ["participant_events.join", "participant_events.leave", "transcript.data"]
    }]
  }
}
```

The callback path matches the offline receiver. The [Create Bot schema](https://docs.recall.ai/reference/bot_create.md) enables mixed video and meeting metadata by default. Both are explicitly disabled. No audio file or separate media output is requested. [Participant events](https://docs.recall.ai/docs/meeting-participants-events) enable membership tracking. Only join, leave and final [real-time transcription](https://docs.recall.ai/docs/bot-real-time-transcription) events are subscribed. No partial text is needed.

[Real-time webhooks](https://docs.recall.ai/docs/real-time-webhook-endpoints) can retry network and unsuccessful HTTP deliveries up to 60 times at one-second intervals. Delivery can still fail. Separate [status webhooks](https://docs.recall.ai/docs/status-change-webhooks-setup-verification) report [bot lifecycle](https://docs.recall.ai/docs/bot-status-change-events) events with the `bot.` prefix including joining_call, in_waiting_room, in_call_not_recording, recording_permission_allowed, recording_permission_denied, in_call_recording, call_ended, done and fatal. Call end alone cannot establish complete delivery. No subscriptions were created.

### Privacy boundary

[Zero Data Retention](https://docs.recall.ai/docs/zero-data-retention) supports real-time delivery and [native transcription](https://docs.recall.ai/docs/recallai-transcription) with this exact English low-latency configuration. Explicit null disables recording-media storage. Omitting retention applies provider defaults. Never strip nulls, silently switch modes or fall back to storage. Verify actual behavior before launch. There is no saved media for replay or asynchronous transcription. Post-meeting extraction must use eligible final text already received in memory. A stream gap must fail closed.

**Tokyo native transcription is documented as processed in Oregon, USA.** Reconfirm location before use. [Storage policies](https://docs.recall.ai/docs/storage-and-playback) treat meeting URLs and custom bot metadata separately. Do not assume media deletion removes passcodes, API records, identifiers, status, billing records or operational diagnostics. No custom metadata is sent. MinuteMate evidence, model processing and Sheets need independent retention and deletion procedures.

Recall can receive and transcribe speech from people who have not opted in before MinuteMate applies its speaker filter. Before any capture, obtain appropriate permission for the bot and processing, explain overseas processing, recipients, retention and withdrawal, and handle late joiners and shared microphones. If permission is absent or ambiguous, do not send a bot. Offer pre-redacted manual input. Platform admission is insufficient.

### MVP consent and final transcripts

Use English finals for extraction. Keep partial events off by default. [Partial updates](https://docs.recall.ai/docs/bot-real-time-transcription) can supply additional timing evidence, but their delivery and correspondence to finals cannot be assumed. The [streaming brief](RECALL_AI_BRIEF.md#identity-and-consent) records the reproduced timing gap and release requirements.

Permission for provider capture must cover everyone before capture starts. If safe participation by late joiners cannot be ensured, keep capture off. Separately, MinuteMate must enforce speaker consent, exclude unknown or uncertain participants and remove applicable buffered speech on withdrawal. Withhold extraction on missing timing, unresolved attribution or delivery gaps. Reconcile delayed participant events before extraction. Offer a pre-redacted manual transcript when safety cannot be established.

### Failures and expenditure

Retrieve, leave and cancel reject nil UUIDs before dispatch. The client handles read errors before closing the response so a cleanup interruption cannot inherit sensitive read errors. Cancellation and termination take precedence over ordinary failures. If both operations are interrupted, the first interruption propagates. If both fail ordinarily, the primary failure category wins. An ordinary close failure after a successful read makes a creation uncertain. Reconcile interrupted creations before any further attempt.

[Errors and limits](https://docs.recall.ai/reference/errors) describe 400 invalid requests, 401 authentication, 402 self-serve credit exhaustion, 403 blocking including firewall rules, 405 invalid operations such as cancellation after dispatch, 409 conflict, 429 throttling and 507 ad hoc capacity exhaustion. Targeted 404 is treated locally as unknown or inaccessible. These categories are operational hints. Unknown shapes and mismatched IDs fail closed. Raw provider details are discarded.

Timeouts are 5 seconds for connection and 15 seconds each for read, write and pool. Only GET retries transient transport failures, timeouts, 5xx or throttling, at most twice with 0.5 and 1 second backoff. Respect Retry-After seconds. Stop for malformed hints, a missing throttle delay or waits over five seconds. Check actual workspace limits before scaling.

**No automatic write retries.** Use one nonzero operation UUID per logical creation. [Idempotency](https://docs.recall.ai/reference/idempotency) scopes Idempotency-Key by user and request path/method. Matching in-flight calls may conflict. Recall attempts to cache completed responses for one hour, with exceptions including 429 and 507. A timeout, transport failure, conflict, unexpected success body or server failure can leave creation uncertain. Stop and reconcile. A new UUID or expired cache can incur a second charge. The offline operation service now reserves the operation before dispatch.

[Bot usage](https://docs.recall.ai/docs/calculating-usage) can include joining and waiting through terminal status. Native transcription is metered separately. Zero retention does not make calls free. Recheck [pricing](https://www.recall.ai/pricing), [balance rules](https://docs.recall.ai/docs/billing-faq), limits and spending caps before any live trial.

## Manual steps later and prerequisites for live operation

1. Leave disabled until the next phase is authorized. Confirm the Tokyo workspace, payment limits, platform policies, processing location and pre-capture consent procedure.
2. When authorized, open the [Tokyo developer dashboard](https://ap-northeast-1.recall.ai/dashboard/developers/api-keys) in MinuteMate Demo. Manually provision a workspace REST API key and separately obtain the [workspace verification secret](https://docs.recall.ai/docs/authenticating-requests-from-recallai). Check legacy dashboard signing separately. Never substitute MCP credentials. Only legacy dashboard status requests use an endpoint-specific signing secret.
3. Store both values separately in a server-side secret manager and inject the matching variables above. Do not paste values into chat, shell history, source or client-side code.
4. Before live use, require authenticated host initiation and durable reservation of the operation UUID, ownership, bot ID and reconciliation state. Validate the offline receivers, recording binding, replay protection, gap handling and closing reconciliation against live contracts after separate authorisation. Disable request capture in proxies and tracing. Confirm ownership of the public origin and configure status delivery separately.
5. Only in an approved isolated environment, set the public origin and enable the configuration for the doctor. Check local readiness. Separately authorize and budget any future live verification of URLs, permissions, signatures, speaker attribution, ZDR and billing on both platforms.
