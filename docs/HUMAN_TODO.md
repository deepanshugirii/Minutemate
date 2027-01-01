# Before advancing

- Tell the mentor that baseline work preceded documented discovery. The guideline requires the agreed metric before building and repeating a missed week. Agree on remediation without backdating evidence.
- Recruit a recurring meeting host. If unavailable, ask the mentor for a simulated customer brief describing persona, workflow, pain and success metric.
- Hold both discovery sessions using the source guideline questions. Watch the workflow, time manual notes, identify the system used and agree on one metric. Record anonymised notes within the guideline deadline and complete its scorecard. Confirm both Week 1 gates with the mentor.
- Obtain permission before collecting examples. Remove personal, financial and health details. Keep real snippets under data/real/ and review staged changes manually.
- Review the synthetic baseline and its failure cases. Choose the provider and create a dedicated test Sheet before the integration phase. Keep credentials outside Git. Push only after reviewing commits.

## Provider evaluation

- Choose OpenAI or Anthropic and create a restricted API key in that provider's console. Use a secret manager to export OPENAI_API_KEY or ANTHROPIC_API_KEY, LLM_PROVIDER set to openai or anthropic, and LLM_MODEL_FAST set to a model available to your account. Choose a model supporting the adapter's structured outputs and temperature setting. The app does not read .env automatically.
- Use synthetic inputs. Remote evaluation sends opted-in text to that provider and may incur charges. Run `make eval VERSION=v1_prompt SPLIT=dev` and repeat with v2_optimised. Inspect fallback_rate and json_validity_rate before using the results. Only adjust from dev.
- After freezing the code, run both versions with SPLIT=challenge, then run `make report`. The original templated test set is optional regression evidence. Runs using mock or relying entirely on provider failure are excluded from quality comparisons.

## Google Sheets connection

- Create a Google Cloud project. Enable the Google Sheets and Drive APIs. Under IAM & Admin, create a service account without project-wide roles. If permitted by your organization, create a JSON key and keep it outside the repository in a secure store.
- Create a dedicated test spreadsheet and a blank tab named Minutes. Share only this spreadsheet with the service account client_email as Editor. Copy the spreadsheet identifier between /d/ and /edit in its address.
- Export GOOGLE_SERVICE_ACCOUNT_JSON with the complete JSON from your secret store, GOOGLE_SHEET_ID with the identifier and GOOGLE_SHEET_TAB with the exact tab name. Set DATABASE_URL identically for the host service and worker. Use the same working directory when using relative SQLite paths.
- Run the fake test in the README first. For a live trial, explicitly review and queue synthetic points through the service as demonstrated by the test. Start one worker with `.venv/bin/python -m app.integrations.outbox`. It sends all pending approved jobs to the configured sheet. Verify the IDs, exact quotes and approved wording. Stop with Control-C. Never commit keys or share a populated private database.

## Run both versions on dev with OpenAI (macOS zsh)

Use a model on your account that supports Chat Completions, strict JSON Schema and temperature zero. These commands send the opted-in synthetic dev segments to OpenAI and may incur charges. The key prompt hides your input. Keep the key out of files and shell history.

```zsh
cd /Users/deepanshugiri/Desktop/MinuteMate
make setup
export LLM_PROVIDER=openai
read -r "LLM_MODEL_FAST?OpenAI model ID: "
export LLM_MODEL_FAST
read -rs "OPENAI_API_KEY?OpenAI API key: "
echo
export OPENAI_API_KEY
make eval VERSION=v1_prompt SPLIT=dev
make eval VERSION=v2_optimised SPLIT=dev
unset OPENAI_API_KEY LLM_PROVIDER LLM_MODEL_FAST
```

Each command prints its JSON path. Check config.provider, config.split, models, metrics.fallback_rate and metrics.json_validity_rate in those exact files. Dev results are excluded from public reports. A successful command can include rules fallback. Check the attempt records before interpreting quality.

For cost estimates, before running, put the provider's applicable USD rates per million input and output tokens in config/pricing.json. Use an object keyed first by provider, then by exact model ID, with numeric input and output properties. The default empty object leaves costs unknown. This calculation uses flat rates and does not reconcile cached pricing or discounts. Unknown usage or pricing stays null. Set DATABASE_URL in the shell if you want a different database. With default SQLite, inspect the latest records using

```sh
sqlite3 -header -column minutemate.db 'SELECT run_id, version, stage, latency_ms, input_tokens, output_tokens, cost, status, error_type, retries, fallback_used FROM llm_calls ORDER BY id DESC LIMIT 12;'
```

Retries count preceding attempts within the same invocation, starting at zero. Only the final attempt that caused fallback has fallback_used set. Log entries contain metadata only. Eval result files can contain synthetic evidence and outputs.

The hallucination metric checks for extra words in the final rewrite after verification, including repeated words. The verifier checks protected terms and changes in negation count, then restores cleaned evidence when needed. A blocked rewrite can therefore score zero added words. Neither check can reliably detect shifts in the scope of a negation.

## Gemini free-tier dev runs (macOS zsh)

Get a [Gemini key](https://aistudio.google.com/apikey) for a project on the free tier. Check [your project's limits](https://aistudio.google.com/rate-limit) for the model before running. Google lists [Gemini 3.1 Flash-Lite](https://aistudio.google.com/docs/pricing#gemini-3.1-flash-lite) as free for text input and output on the free tier and indicates that free-tier data may be used to improve products. Use only synthetic data. The adapter uses [Google's OpenAI-compatible API](https://aistudio.google.com/docs/openai#structured-output).

The following runs use the same dev data and separate output files. Enter a positive integer no greater than your available requests per minute. Check remaining daily and token limits too. The key is entered without echo. The subshell drops the exported variables when it exits.

```zsh
(
  set -e
  cd /Users/deepanshugiri/Desktop/MinuteMate
  make setup
  export LLM_PROVIDER=gemini
  export LLM_MODEL_FAST=gemini-3.1-flash-lite
  export GEMINI_TIER=free
  read -r "GEMINI_RPM?Requests per minute for this run: "
  [[ "$GEMINI_RPM" == <1-> ]] || exit 1
  export GEMINI_RPM
  read -rs "GEMINI_API_KEY?Gemini API key: "
  echo
  export GEMINI_API_KEY
  make eval VERSION=v1_prompt SPLIT=dev
  make eval VERSION=v2_optimised SPLIT=dev
)
```

GEMINI_TIER selects a local cost estimate only. It cannot change billing or cap charges. The pricing file contains standard text rates for this model. Unknown tiers, missing rates and incomplete usage produce null estimates. A paid project may incur charges even with GEMINI_TIER=free.

Each command prints the model and fallback summaries and its JSON path. Inspect metrics.source_counts before comparing results. Check llm_calls for HTTP429 errors. The sequential eval client spaces starts and retries transient failures with backoff. It respects numeric Retry-After or Google retryDelay hints up to two minutes. Longer waits or exhausted retries trigger rules fallback. If daily quota is exhausted, stop and resume when quota is available. The pacing setting applies per process. Avoid parallel runs on a shared quota.

## Phase 3 host trial

1. Use the local mock demo with synthetic text first. Run the app and any live worker against separate demo and live databases. Never start a live Sheets worker against a demo queue.
2. Before enabling a real provider or Sheets, set DEMO_USER and a private DEMO_PASSWORD, and generate a SESSION_SECRET with `export SESSION_SECRET="$(.venv/bin/python -c 'import secrets; print(secrets.token_urlsafe(48))')"`. Supply these through the environment. Keep them out of Git. Production requires HTTPS and APP_ENV=production. Deployment comes later.
3. Confirm permission before any external processing. After configuring Sheets, run `.venv/bin/python -m app.integrations.outbox` in another terminal with the same live DATABASE_URL and Sheets environment as the live web server. Check the destination and queue before starting. The worker can deliver earlier approvals.
4. Measure manual time with the user before entering a dashboard baseline. Use a fresh dedicated trial database so mock sessions do not skew the average. Record anonymised feedback, change, comparable before and after measurements and evidence on Feedback. Download the log and review it for privacy before merging any approved entries into docs/ITERATION_LOG.md.

## Recall.ai after offline verification

Keep capture disabled. Follow [the database upgrade and future validation checklist](RECALL_WEBHOOKS.md#upgrade-and-later-manual-steps) before any separate live authorisation.

## Phase 3.5B.4 gate

Independently repeat the [synthetic walkthrough](MEETING_MANAGEMENT.md) first. Keep all live integrations disabled until separately authorised. Verify pre-capture controls for late arrivals, processing regions, event and clock contracts, interruption recovery, retention, spend limits and incident procedures before considering provider trials.
