# MinuteMate · active live integration specification

**Phase 3.5B.2** adds [offline signed receivers, durable tracking and recovery](RECALL_WEBHOOKS.md). Live capture remains disabled.

**Phase 3.5B.1 adds a [mock-tested client](RECALL_AI_SETUP.md) alongside the offline simulator.** The English MVP targets Recall.ai meeting bots for Google Meet and Zoom. The current web app still accepts paste and upload. No live bot creation, public webhook, recording, real credentials, deployment or live management UI is included. Other languages are unvalidated. No language detector has been added. See the [roadmap and non-goals](BUILD_BRIEF.md) and [historical benchmark](BENCHMARK.md).

## Data path

```mermaid
flowchart TD
  A[Google Meet or Zoom] --> B[Recall.ai bot - planned]
  B -. future signed POST .-> C[Verify raw bytes and bind bot and recording]
  F[Signed synthetic fixtures] --> C
  C --> D[Normalise participant and transcript events]
  D --> E[Session lock and consent gate]
  S[Offline scenarios] --> E
  H[Trusted application decisions] --> E
  E -->|unknown or denied| X[Discard immediately]
  E -->|granted| M[Bounded final segments in memory]
  M --> G[Recheck consent at end and order rows]
  G --> I[In-memory speaker and text CSV]
  I --> P[Existing ingest and extraction with verifier]
  U[Manual upload or paste] --> P
  P --> R[Review records]
  R -->|host approval and write request| O[Sheets outbox]
  O --> T[Fake Sheet in tests]
```

The two streaming test entry points are the signed adapter and scenario generator. Both feed Session.receive. Only Session.decide accepts trusted host actions. The CLI stops after extraction into an ephemeral review database. An integration test performs the separate host review and delivers to a fake Sheet. Existing web authentication, CSRF, point confirmation, ownership and write rules remain in place.

## Identity and consent

**English MVP policy.** Obtain permission before provider capture. MinuteMate's subsequent consent filter cannot undo audio processing that has already happened. Use final transcript events for extraction and leave partial subscriptions off by default. Exclude unknown or uncertain participants. Withdrawal removes applicable buffered speech. If timing is missing, attribution is unresolved or delivery gaps remain, withhold extraction and offer pre-redacted manual input.

**Reproduced timing limitation.** In a signed synthetic stream a speaker joined at 1 s and consented at 2 s. A partial began at 1.9 s. The shifted final covered 3–4 s. With only the final, the offline session extracted one row. With the partial delivered before or after the final but before cutoff, it extracted none. Finals cannot establish when unseen speech actually began. Partial evidence can reveal a conflict but cannot guarantee detection. A late leave after cutoff cannot retract an extracted row.

**Required before live use in Phases 3.5B.2 and 3.5B.3**

- Enforce permission before capture and show the host each participant's consent state. Establish a safe procedure for late joiners that prevents unpermitted capture. Keep capture disabled if this cannot be ensured.
- Validate provider timing and attribution. Detect missing or ambiguous events. During meeting closure reconcile delayed membership and transcript deliveries before irreversible extraction. A call-ended notification alone is insufficient.

```mermaid
stateDiagram-v2
  [*] --> UNKNOWN: join
  UNKNOWN --> GRANTED: explicit opt-in
  UNKNOWN --> DENIED: decline
  DENIED --> GRANTED: fresh opt-in
  GRANTED --> GRANTED: newer grant retires old keys
  GRANTED --> WITHDRAWN: purge pending speech
  GRANTED --> DENIED: purge pending speech
  WITHDRAWN --> GRANTED: fresh opt-in only
  GRANTED --> UNKNOWN: rejoin
  DENIED --> UNKNOWN: rejoin
  WITHDRAWN --> UNKNOWN: rejoin
```

- Each session is explicitly provisioned for a recording. A decision must match the participant ID and current join delivery. The display name is only a label. A unique suffix keeps identical names distinct when the legacy parser normalises them. A changed ID starts unknown. An ambiguous or shared identity must stay unapproved.
- Decide on a trusted recording-relative clock. Older decisions cannot supersede newer ones. A grant loses a timestamp tie. Only speech strictly after the grant and wholly before any leave is eligible. Delayed pre-grant speech and boundary crossings are dropped. Reuse of an ID purges its previous buffered epoch, even if this loses valid points. A normal leave preserves earlier eligible speech. Withdrawal also works after leave before finalisation.
- Denial or withdrawal removes pending segments. Excluded keys stay blocked for the session, without text. Re-grant cannot restore them. Neither a join, admission, platform prompt nor a recording permission is consent. The app filters by attributed speaker. It cannot reliably remove a mention of a third party inside someone else's approved speech.
- The adapter must transiently parse the incoming body in memory. Only envelope identifiers, timing and attribution are used to decide eligibility. No saving, model use, application logging or queued transcription before that decision. Avoid request body logging, debug dumps, tracing payloads, disk-backed request spooling and transcript-bearing exceptions at every layer in 3.5B. Never use speech as an event identifier.
- Inform everyone **before capture** about the bot, provider processing, audience, evidence, model provider, destination, retention, withdrawal and alternatives. Follow host and organisation policy. If permission for the bot itself is missing, do not join. Offer a pre-redacted upload instead. Recall can receive speech before MinuteMate can filter it. This design establishes no legal compliance or provider-side retention guarantee.

## Lifecycle and finalisation

```mermaid
stateDiagram-v2
  [*] --> Created
  Created --> Connecting: explicit connect
  Connecting --> Active: start
  Active --> Interrupted: gap
  Interrupted --> Active: reconnect with gap flag
  Interrupted --> Incomplete: end
  Active --> Incomplete: gap flagged or limit or timeout
  Connecting --> Incomplete: timeout
  Active --> Finalising: clean end under lock
  Finalising --> Completed: extracted or empty
  Finalising --> Failed: extraction error
  Connecting --> Failed: simulated rejection
  Active --> Failed: provider failure
```

**Consent periods.** A participant's join delivery and latest accepted grant time identify the only open period. A strictly newer grant retires all earlier observed keys immediately, even when no withdrawal has arrived yet. This deliberately sacrifices earlier points on repeated grants. A delayed withdrawal for that earlier period cannot remove the newer grant or restore the retired keys. Older grants are ignored. A denial or withdrawal wins a tie with a grant in either order. Equal-time refusals both close consent. Timestamps at either boundary are excluded.

**Stable internal segments.** The simulator must use one stable logical ID per utterance across retries and revisions. Each open key tracks the earliest observed start, latest observed end and identity type separately from the chosen final. Partial text is never retained. A change of identity type for the same key is ambiguous and invalidates it. Withdrawal, denial and ID reuse block all observed keys for that participant, including outstanding partials. A delayed leave also checks observed ends. A blocked key stays blocked until close, even if the text or time changes. A genuinely new stable key with eligible times can pass after a fresh grant. The delivery limit bounds all identity metadata. No transcript hashes or full consent history are needed.

**Ordering.** Times are recording-relative integer microseconds. Application and provider deliveries have separate deduplication namespaces. First delivery wins for a delivery ID. Every distinct delivery contributes timing evidence before text selection. A late partial or lower revision cannot replace a selected final, but can invalidate the entire key if its bounds cross a grant or leave boundary. A correction cannot narrow the observed bounds. At cutoff, recheck those bounds against membership and consent. An observed end beyond meeting end on a buffered key makes the session incomplete. Equal revisions with identical timing and text are duplicates. Conflicting equal revisions invalidate the key when that revision is currently selected. A higher revision replaces eligible evidence or blocks the key if it violates consent. An ineligible first observation also blocks the key. Final rows sort by start, end, participant and segment. Correction revisions are an internal capability only.

**Outstanding maintenance from 3.5A.** Two conflicting older finals can invalidate a key if they arrive before a higher revision. If the higher revision is already selected, lower revisions contribute timing evidence but their conflicting text is ignored. This can make the result order-dependent. Define a consistent policy and add mixed-priority conflict permutations separately. Phase 3.5B.1 leaves streaming behavior unchanged.

**Recall identity and timing.** A participant and word interval are only a local deduplication key. The signed subset cannot prove that a shifted interval represents new speech. After a refusal, re-grant, participant ID reuse or ambiguous interval exclusion, purge that participant's interval-derived rows and exclude further such rows for the recording. This can lose valid speech, including after renewed consent. Other participants remain independently eligible. A first grant with no observed ambiguity still relies on provider attribution and timing. Missing events, unseen shifts and shared identities require live validation. Use manual pre-redacted input if attribution is uncertain.

The official [real-time event schema](https://docs.recall.ai/docs/real-time-event-payloads) allows a null word end in both partial and final arrays. After signature and structure checks, any such word yields a text-free control that closes an open session as incomplete with reason `uncertain timing`. No end is estimated and no extraction runs. Missing or malformed timing raises a generic error instead. An adapter exception alone does not notify a session. A future receiver must mark affected streams incomplete on unverifiable gaps.

**Cutoff.** A clean internal end freezes eligible rows under the session lock when entering finalising. Decisions applied before that transition count. Queued or later deliveries, even with earlier timestamps, are ignored after it. The synchronous callback executes outside the lock so diagnostics remain available. Empty sessions skip it. There is at most one callback invocation per in-memory session object. This gives no exactly-once success guarantee. Callback failure is terminal, even after a model attempt or database commit. Side effects may remain. Repeated end events do not retry the callback.

**Required in Phase 3.5B.** Reconcile pending decisions and late provider events during a host-visible closing window before issuing internal end. A single call-ended webhook is insufficient. Persist replay and recording ownership metadata, reserve finalisation atomically across workers, detect orphaned runs on restart and reconcile uncertain model and database effects before any idempotent recovery. Keep excluded text out of durable state. None of these live coordination mechanisms are implemented here.

**Limits.** Each session allows 10,000 distinct deliveries, 8,192 characters per segment and 1,000,000 buffered UTF-8 text bytes. At cutoff, also measure the eligible CSV against the parser's configured upload limit (default 2 MiB). Count UTF-8 bytes including header, repeated speaker labels, quoting, delimiters and CRLF. Equality is allowed. Overflow closes the session as incomplete with reason `capacity`, without truncation or callback. An idle watchdog starts on connect and expires after 900 seconds without new deliveries. Repeated starts during active or interrupted states preserve the original start and gap flag. Close releases speech, replay keys, participant metadata and callback references. Locked summaries retain aggregate counts. Release the session object after reading counts. These are local engineering limits. Concurrent scenario workers own separate sessions and in-memory SQLite databases. The lock is per object, with no distributed coordination or durable replay ledger. Finalisation runs synchronously and needs bounded external timeouts before live use.

**Recovery.** Any interruption invalidates the recording even after reconnection. Idle, capacity, invalid order and gaps produce incomplete status without extraction. An explicit provider failure control or callback exception ends the session as failed. Reasons never include provider bodies. Memory disappears on restart. No automatic resume exists. An end alone cannot complete a fresh session. Before live operation, durably reserve one session per recording, mark orphaned runs incomplete on restart, prevent duplicate workers and reject unknown or replayed sessions. Never reconstruct completion from a new start and end alone. Use **New meeting** for replacement paste or UTF-8 TXT, VTT, SRT or CSV with speaker,text headers. Reconfirm speakers and review before export. Do not append a replacement to a partial draft.

## Recall.ai research and Phase 3.5B checklist

The links below are official provider references. Read-only MCP metadata confirmed MinuteMate Demo in Tokyo. REST credentials, entitlements and live delivery remain unverified. The [client setup](RECALL_AI_SETUP.md) documents the implemented offline contracts and remaining live checks.

- [ ] Confirm the workspace, billing and regional credentials in the [regions guide](https://docs.recall.ai/docs/regions). Tokyo uses https://ap-northeast-1.recall.ai as the base. Keep API keys and verification secrets server-side. Confirm processing locations separately.
- [ ] Check meeting access and bot policies on both platforms. [Bot lifecycle](https://docs.recall.ai/docs/bot-status-change-events) includes bot.joining_call, bot.in_waiting_room, bot.in_call_not_recording and bot.in_call_recording. Handle bot.recording_permission_denied, bot.call_ended, bot.done and bot.fatal. Dashboard events such as transcript.failed and transcript.done are separate from real-time delivery. Offline status mapping and authenticated controls are covered in [meeting management](MEETING_MANAGEMENT.md). Live validation remains open.
- [ ] Review [recording controls](https://docs.recall.ai/docs/recording-control). Prefer explicit host initiation after notice. For [English transcription](https://docs.recall.ai/docs/bot-real-time-transcription) evaluate recording_config.transcript.provider.recallai_streaming with mode prioritize_low_latency and language_code en. Configure recording_config.realtime_endpoints for only necessary data. Verify default media outputs, diarization, attribution, clock alignment and rejoin IDs with consenting synthetic speech on each platform.
- [ ] Review [storage and deletion](https://docs.recall.ai/docs/storage-and-playback) and [zero data retention](https://docs.recall.ai/docs/zero-data-retention). Explicit recording_config.retention set to null requests recording-media ZDR. Omission uses defaults. Recall documents compatibility with the English low-latency mode. Verify actual support and settings before capture, including separately started recordings. API metadata and third-party processing have separate policies. ZDR limits replay and recovery. If retention is justified, agree timed expiry, deletion and recording.deleted verification. Review downstream evidence, model and Sheet deletion separately.
- [ ] Implement HTTPS routing and bind the authorized host to expected bot and recording. The offline adapter implements [workspace verification](https://docs.recall.ai/docs/authenticating-requests-from-recallai) for real-time bot requests. Verify webhook-signature v1 against the exact webhook-id, webhook-timestamp and raw bytes joined with dots using HMAC-SHA256 and the decoded whsec_ secret. Local limits are 128 KiB and ±300 seconds. Reject missing signatures. Check legacy Svix settings separately for dashboard events. Authenticate before parsing. Persist only necessary replay metadata for live delivery.
- [ ] Validate [real-time payloads](https://docs.recall.ai/docs/real-time-event-payloads) against actual samples. The adapter reads data.bot.id, data.recording.id and data.data.participant.id. participant_events.join and participant_events.leave use timestamp.relative. transcript.data is final and transcript.partial_data provisional. The adapter accepts documented word arrays and a single-object fixture extension. Complete intervals use earliest start and latest end in relative seconds. The local interval key can collapse distinct utterances with identical boundaries or miss revisions with shifted boundaries. Confirm semantics before release.
- [ ] Design fast acknowledgement and gap detection. [Real-time webhooks](https://docs.recall.ai/docs/real-time-webhook-endpoints) may retry network failures and non-2xx responses up to 60 times at one-second intervals. Verify replay identifiers, reconcile missing events and fail closed on malformed or unattributed input. Choose capacity and backpressure limits. Do not persist unfiltered events.
- [ ] Validate actual charges in Phase 4.1. [Advertised pay-as-you-go pricing](https://www.recall.ai/pricing) lists $0.50 per active bot hour and $0.15 per hour for built-in transcription. At those rates one hour of both services would cost $0.65 before storage, model or hosting fees. Verify plan, available credits, rounding, free allowances and overages. Track bot and recording IDs, recorded duration, provider, billed usage, retries, failures and storage separately from LLM tokens. Keep estimates separate from invoices and missing totals unknown.

## Reproduce locally

After make setup, use the project Python. Runtime needs no keys or external services.

```sh
.venv/bin/python -m app.streaming.simulator --scenario mixed
.venv/bin/python -m app.streaming.simulator --scenario all
.venv/bin/python -m pytest -q tests/test_streaming.py
make check
.venv/bin/ruff format --check app/streaming app/review.py app/observability/llm_log.py tests/test_streaming.py
```

| Scenarios | What to inspect |
|---|---|
| normal, mixed, withdraw, late, names, rejoin | Stand-up, Bob declining, Charlie withdrawing, late opt-in, identical names and new join |
| duplicate, reorder, correct, delayed, repeat | Retries, chronology, provisional and corrected speech, late excluded speech and repeated end |
| recover, interrupt, none, social, injection | Gaps with and without reconnect, no permission, no actions and untrusted instructions |
| auth, credits, permission, concurrent | Simulated failure reasons and two isolated sessions |

Accepted counts eligible final writes including replacements. Removed counts invalidated buffered entries. Neither is an extracted-point count. CLI output contains only diagnostic fields. Signed synthetic provider fixtures and dummy keys live in tests/test_streaming.py. The simulator is unsuitable for estimating model quality or live provider reliability.
