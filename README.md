# Minutemate
Turns meeting transcripts into host-approved action items, for opted-in speakers only, logged to Google Sheets.

## Phase 2 · extraction, review and Sheets

The backend now supports consent-filtered extraction, host review and queued Sheets writes. The default provider is an offline mock. Web pages and login are pending. The primary baseline is v0_rules on challenge. The templated test set is a regression check.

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

See [human setup](docs/HUMAN_TODO.md) before any remote use. Keep private evals local. Model routing, caching, an agent and the web interface are outside this phase.
