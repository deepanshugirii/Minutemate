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
