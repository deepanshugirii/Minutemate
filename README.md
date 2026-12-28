# Minutemate
Turns meeting transcripts into host-approved action items, for opted-in speakers only, logged to Google Sheets.

## Phase 1 · offline rules baseline

The description above is the product goal. This checkout parses transcripts and evaluates rules locally. It has no web server, model calls, approval workflow or external writes yet.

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
- The hallucination check detects additional words beyond cleaned evidence. It cannot detect every meaning change. The consent check requires exact source spans from allowed turns. JSON validity checks serialized meeting outputs. Latencies use nearest ranks and include parsing and extraction on this machine. No model is used, so there are no tokens, cache statistics or priced calls.
- evals/report.py selects the latest reportable test JSON per version. Explicit `--provider mock` runs are smoke checks only. For consented anonymised data, follow the case schema with synthetic set to false in data/real/*.jsonl. Run `.venv/bin/python -m evals.run_eval --include-real` locally. Combined results contain quotes and stay in ignored private-results/. Never share these files.

## Challenge benchmark

Run `make eval SPLIT=test`, then `make eval SPLIT=challenge` and `make report`. See [benchmark conventions](docs/BENCHMARK.md) and the [side-by-side results](docs/EVAL_REPORT.md). Use joint action correctness to check complete capture and populated-field recall to isolate owner and deadline failures. The original generator only regenerates dev and test.
