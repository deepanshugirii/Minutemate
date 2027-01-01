# MinuteMate

The English-only MVP targets Google Meet and Zoom through Recall.ai bots. Meeting management is available in explicit offline simulation. Live access remains disabled. Today hosts can upload or paste transcripts, verify extracted decisions, actions and questions, and approve delivery to Sheets. Other languages are unvalidated.

## Phase 3.5B.3 · Meeting management

[Run the local demo on macOS](docs/MEETING_MANAGEMENT.md) to manage a synthetic bot, record consent, reconcile a meeting and review notes before a mock Sheets write. Use a fresh SQLite file. Both live integration and simulation default off. No paid service is required.

## Phase 3.5B.2 · signed offline webhooks

[Webhook architecture and recovery](docs/RECALL_WEBHOOKS.md) covers synthetic receivers, durable creation reservations, consent and delayed finalisation. Run `.venv/bin/python -m pytest -q tests/test_webhooks.py`. Normal startup leaves these routes disabled. No live creation route exists.

## Phase 3.5B.1 · Recall.ai client

The [Recall.ai setup guide](docs/RECALL_AI_SETUP.md) covers Tokyo, credentials, consent, Oregon transcription processing and zero recording-media retention. The client is disabled by default and tested with mocked HTTP only. No live bot, webhook listener or credentials are needed. Run `.venv/bin/python -m app.integrations.recall.doctor` for a network-free configuration check.

## Phase 3.5A · offline streaming

After setup, run these from the repository root. Synthetic scenarios use a mock model and isolated memory. No account required.

```sh
.venv/bin/python -m app.streaming.simulator --scenario normal
.venv/bin/python -m app.streaming.simulator --scenario all
.venv/bin/python -m pytest -q tests/test_streaming.py
make check
```

See the [updated build brief](docs/BUILD_BRIEF.md), [active specification and diagrams](docs/RECALL_AI_BRIEF.md) and [benchmark scope](docs/BENCHMARK.md). The existing Gemini challenge results are historical mixed-language results.

Offline sessions invoke extraction at most once per object. A failed callback is terminal. Ambiguous Recall intervals can exclude a participant for the rest of the recording, and a null word end makes the session incomplete. See the [consent and recovery policies](docs/RECALL_AI_BRIEF.md#lifecycle-and-finalisation) before interpreting results.

## Phase 3 · local web workspace

Use Python 3.11+ and Make. From the repository root in a fresh terminal run

```sh
make setup && make run
```

Open [MinuteMate](http://127.0.0.1:8000) and choose **Fill demo credentials** then **Sign in** (local defaults `demo` / `minutemate`). If this terminal still has Gemini exported, use `LLM_PROVIDER=mock make run` after setup. Setup downloads checksum-verified HTMX and Chart.js. The mock demo needs no API keys or frontend build.

1. Choose **Try a sample** or paste a labelled transcript and click **Detect speakers**. File uploads also support UTF-8 TXT, VTT, SRT and CSV with speaker,text headers. Give each participant a distinct label.
2. Select consenting speakers and confirm. Pick the version before confirming. V2 is the default. The status page polls until review opens.
3. Compare quotes with rewrites. Confirm low-confidence items individually. Editing approves the new wording. Rejections stay out of delivery.
4. **Write approved points to Sheet** enqueues approved rows. In mock mode with no Sheets worker they stay local. Keep the demo database separate from live delivery.
5. Open **Dashboard** for workspace metrics or **Evaluations** for synthetic scores and failures. **Glossary** maintains reference terms and people for review. **Feedback** exports an iteration log for human review.

Use one server process. In-flight extractions are held in memory and lost on restart. Saved evidence, reviews, feedback and queued writes persist in SQLite by default. Browser sessions expire after eight hours. Public demo credentials are only for local synthetic use. For private setup see [human steps](docs/HUMAN_TODO.md) and [web code tour](docs/CODE_TOUR.md).

## Backend and benchmarks

The backend now supports consent-filtered extraction, host review and queued Sheets writes. The default provider is an offline mock. The primary baseline is v0_rules on challenge. The templated test set is a regression check.

Use Python 3.11+ and Make on macOS or Linux. From the repo root run

```sh
make setup
make check
make eval VERSION=v0_rules
make report
```

No API keys needed. Activate the staged privacy scan on a fresh clone with `git config --local core.hooksPath .githooks` after checking for existing hooks. Also review diffs manually. Pattern checks cannot detect all personal information.

Read [cleaning rules](docs/DATA_CLEANING.md), the [generated report](docs/EVAL_REPORT.md), and [human tasks](docs/HUMAN_TODO.md). The parser, consent filter and rule registry live in app/. Run the following for development only.

```sh
.venv/bin/python -m evals.run_eval --split dev
```

## Reading results

- evals/cases holds frozen synthetic JSONL. Each group uses scripted events and a different cast and project. Dev and test share templates, so high scores may reflect repetition. Tune only on dev. Running ` .venv/bin/python -m evals.generate_synthetic` replaces both files. Do this only to reproduce the originals.
- The synthetic date convention uses the Monday of the following week for next week. Bare kal has no date. The baseline resolves explicit ISO dates only. Its fixed low confidence is a policy choice, not a learned probability.
- evals/metrics.py pairs quotes greedily by highest multiset word Dice overlap of at least 0.6 for the same speaker. Precision divides matches by predictions and recall divides by labels. Field accuracy includes correct nulls on matched points. Calibration uses equal-width bins and counts a prediction as correct when matched with correct type, owner and date. ECE weights absolute gaps by bin size.
- The hallucination check detects additional words beyond cleaned evidence. It cannot detect every meaning change. The consent check requires exact source spans from allowed turns. JSON validity checks serialized meeting outputs and counts invalid first attempts or fallback as failures. Latencies use nearest ranks and include parsing and extraction on this machine. Rules and mock use no paid model. Remote calls can report token usage. Unpriced calls display n/a.
- evals/report.py selects the latest reportable JSON per version and split. Explicit `--provider mock` runs are smoke checks only. For consented anonymised data, follow the case schema with synthetic set to false in data/real/*.jsonl. Run `.venv/bin/python -m evals.run_eval --include-real` locally. Combined results contain quotes and stay in ignored private-results/. Never share these files.

## Challenge benchmark

Run `make eval SPLIT=challenge`, then `make eval SPLIT=test` and `make report`. See [benchmark conventions](docs/BENCHMARK.md) and the [side-by-side results](docs/EVAL_REPORT.md). Use joint action correctness to check complete capture and populated-field recall to isolate owner and deadline failures. The original generator only regenerates dev and test.

## Exercise the backend locally

```sh
.venv/bin/python -m pytest -v tests/test_review.py
LLM_PROVIDER=mock make eval VERSION=v1_prompt SPLIT=dev
LLM_PROVIDER=mock make eval VERSION=v2_optimised SPLIT=dev
```

The [integration test](tests/test_review.py) shows how to assemble the backend. Use a transaction from app/db.py for each host action. Supply a trusted host ID and explicitly confirmed speaker list to app/review.py. Ingest stores extracted evidence and review metadata. Review accepts approve, edit or reject. An edit with confirmation approves the revised wording. The evidence JSON remains the initial extraction. Current status lives on the point row. Request a write separately and commit it before starting delivery.

The worker uses one configured destination and one process. Keep the destination fixed while jobs are pending. Use a dedicated worksheet with sufficient grid space and no other writers. Retry after an uncertain response rechecks the point ID column. Check Outbox.last_error for provider failures. Database timestamps for review and delivery use UTC.

Both versions share the validator and retry path in app/pipeline/extractor_v1.py. The model selects an index into filtered segments. The server reconstructs the quote and speaker, checks owner evidence and caps uncertain results. The current roster consists of opted-in speakers present in the transcript. V2 adds examples from dev and calendar resolution. The verifier uses word and date checks and can miss meaning changes. The mock generates drafts with the rules extractor. Its output cannot establish AI effectiveness.

See [human setup](docs/HUMAN_TODO.md) before any remote use. Keep private evals local. Model routing, caching and an agent are outside this phase.
