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
