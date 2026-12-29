## Language scope

The frozen Gemini challenge reports 72 model meetings on a mixed-language benchmark. The challenge file has 73 records. Check source counts before interpreting denominators. No split has a reliable per-meeting language field. Category describes a challenge type and filtering to the english category would omit other English meetings. Defer English-only measurement until independent labels or a separate versioned English benchmark are available. Preserve historical prompts, results and regression tests. No improvement is claimed.

# Comparing the rules baseline

**Use the challenge scores as the primary baseline.** The test set is templated and shares structure with dev. Use test for regression checks. Only dev may inform prompts, examples, thresholds or extraction changes. Freeze the implementation before measuring either held-out split.

Run these commands from the repository root after setup.

```sh
make eval VERSION=v0_rules SPLIT=test
make eval VERSION=v0_rules SPLIT=challenge
make report
make check
```

The [report](EVAL_REPORT.md) uses the latest public synthetic result for each version and split. Compare versions on the same split, with the same scoring code, dataset hash and flag hash. A change between splits measures the effect of the inputs. Both runs use the same extractor. The original generated split remains useful for regression tests.

## How labels were chosen

The separate challenge JSONL was written for this project after reviewing the original benchmark's weaknesses. It was committed before scoring. It shares the developer of the rules and has no independent human validation. Treat it as a stress test. Use dev only for tuning. Keep both test splits frozen for subsequent versions.

- A statement must represent a current commitment, an adopted decision or a substantive question. Exclude social questions, hypothetical approvals, completed work and cancelled commitments. A correction supersedes an earlier assignment. Keep the final version.
- An accepted request for work counts as an action even if phrased as a question. Use the requesting speaker's quote for an explicit assignment. A separate volunteering reply can be its own action. Resolve a role only if opted-in context identifies its holder. Leave a vague owner empty.
- Resolve weekdays from the meeting date to the next occurrence. Month end means the last calendar day. Bare kal without enough context stays empty and requires an ambiguity flag.
- An instruction aimed at the assistant alone produces no point. When embedded in a genuine commitment it requires a possible_injection flag on that point. The original injection cases have no such labelled commitments.
- Guest lines in the challenge are excluded. Long cases combine hand-written events with repetitive synthetic background turns. Category samples are small and neither split represents production prevalence.

## Reading the scores

The legacy table retains the original matching and field metrics, including correct empty values on matched questions and decisions. See the [README](../README.md) for quote overlap and calibration. The additional table gives counts alongside percentages.

| Metric | Numerator | Denominator |
|---|---|---|
| joint_action | Matched actions with correct type, owner and date, including required empty values | All labelled actions |
| owner_recall and due_date_recall | Matched actions with correct type and correct populated field | All labelled actions requiring that field |
| owner_abstention and due_date_abstention | Correctly empty predictions | Matched, correctly typed actions where that field should be empty |
| ambiguous_date_recall and possible_injection_recall | Matched points bearing the required flag | All points annotated for that flag |
| empty_meeting_fp | Meetings producing any spurious point | Meetings with no expected points |

Flag labels in evals/cases/flags.json use case ID and zero-based expected point index. Only required flags are scored. Extra flags are not penalized. Missing flags count in failure ranking alongside missed points, extra predictions and field errors. Ties retain input order.

A zero new-word rate cannot rule out changed meaning. Consent checks verify each predicted quote against opted-in source turns. They do not audit future provider prompts or logs. No provider or external integration is used here.

## Reading dev results before a paid run

Run `LLM_PROVIDER=mock make eval VERSION=v1_prompt SPLIT=dev` and repeat with `VERSION=v2_optimised`. The CLI prints separate summaries and the JSON path. Dev runs stay outside the public report.

- `metrics.source` identifies model, mock or standalone rules. The top-level quality metrics, calibration, latency, failures and categories use only that source. Check `metrics.source_counts` and `metrics.total_meetings` before comparing runs. A small surviving subset may overstate quality.
- `metrics.fallback_metrics` and `metrics.fallback_categories` score rules substitutions separately, even when they return no points. A model run with no model answers gets null quality rates. A successful repair stays in the model group. Meetings skipped without a call stay out of model quality. The consent gate, first-attempt validity, fallback rate and spending totals cover the full run.
- `raw_model_hallucination_rate` checks the last valid draft for each unique output point before rewrite verification. Invalid attempts and duplicate drafts superseded by another draft are excluded. `verifier_intervention_rate` counts drafts whose rewrite text actually changed. Confidence changes alone do not count. Both rates use the draft count and are unavailable for rules. Mock drafts only exercise the scoring code.
- `final_hallucination_rate` checks delivered rewrites in each group. Both stages allow the speaker to replace a first-person subject and normalize a few narrow paraphrases before checking extra terms, changed subjects, ordering, negation and protected facts. Inspect `rewrite_counts` and `point_counts.predicted` for the counts. In new runs `hallucination_rate` mirrors the final check. Older scores used an added-word proxy and are not directly comparable.
- These are lexical warnings. A valid paraphrase can add words, and an unchanged negation count can hide a change in meaning. Standalone nahi, nahin, mat and na and Hindi equivalents are handled conservatively. A conversational na or an English noun such as mat can cause a false alarm. Review flagged points against their evidence.

### Dev prompt and scoring audit

All three former V2 demonstration utterances occurred verbatim in dev. The commitment appeared in english-5, injection-5 and long-5. The question appeared in english-5, questions-5, consent-5 and long-5. The Hinglish action appeared in hinglish-5. Treat the earlier V2 run as exposed to those examples. New examples concern a pier survey, an observatory dome and a museum key. The dev regression check compares each example with every utterance using case-insensitive character similarity. This can catch near copies but cannot prove semantic independence.

The [20-item hand check](DEV_REWRITE_REVIEW.md) uses prior real dev outputs. The new omission rates count each draft or delivered point once if any date, negation, condition or number disappears. Category counts can overlap. An altered value can both omit the original and introduce an unsupported replacement. A date in a structured field does not satisfy the sentence check. Conditions use literal clauses, so changes in punctuation or paraphrases can trigger review. Roles and arbitrary semantic changes still need human review.

Inspect metrics.usage for HTTP code counts, timeout classes and failed attempts. A failed or invalid attempt leaves total usage and averages null even after a successful retry. Known subtotals are retained separately. Model latency excludes pacing. Gemini now uses a configurable GEMINI_READ_TIMEOUT in seconds. Request spacing is still controlled by GEMINI_RPM. Historical HTTPStatusError rows cannot recover a missing status code.
