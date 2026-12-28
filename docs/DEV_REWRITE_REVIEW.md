# Gemini dev rewrite review

These are 20 distinct final outputs selected from saved dev failure records for manual review. The labels use the revised scoring code on earlier Gemini outputs. This targeted sample cannot estimate an overall rate. The old files do not preserve raw drafts.

**Review** means the wording triggered the unsupported-fact check. **Clear** means no warning. Omission labels refer to the sentence even if a separate structured field retained the value. A dash means none detected. Enter your own judgment in the last column.

| # | Source | Speaker and evidence | Final rewrite | Factuality | Omitted | Your correction |
|---|---|---|---|---|---|---|
| 1 | v1 · dev-separate_tasks | **Mai** — I'll proof the menu tonight. | Mai will proofread the menu. | Clear | dates | |
| 2 | v1 · dev-separate_tasks | **Ian** — Which translation is final? | Which translation version is considered final? | Review | — | |
| 3 | v1 · glossary-5 | **Ira** — The Quartz DRI will prepare the pricing sheet by 2028-03-03 | Ali will prepare the pricing sheet for the Quartz project. | Review | dates | |
| 4 | v1 · english-5 | **Ira** — I will prepare the pricing sheet by 2028-03-03. | Ira will prepare the pricing sheet. | Clear | dates | |
| 5 | v1 · english-5 | **Ali** — Who has the latest pricing sheet? | Who is in possession of the most recent pricing sheet? | Clear | — | |
| 6 | v1 · dev-negative_decision | **Paz** — We voted not to renew the studio lease. | The team decided not to renew the studio lease. | Review | — | |
| 7 | v1 · dev-year_boundary | **Rin** — I'll ship the proofs the day after tomorrow. | Rin will ship the proofs. | Clear | dates | |
| 8 | v1 · overlap-5 | **Ira** — [overlap] I will prepare the pricing sheet | Ira will prepare the pricing sheet. | Clear | — | |
| 9 | v1 · dev-conditional_offer | **Sal** — If I get the fellowship I might mentor next term. No promises. | Sal will determine if they will mentor next term pending the outcome of their fellowship application. | Review | negation, conditions | |
| 10 | v1 · dev-numeric_exception | **Max** — I will amend line 3 on the order. | Amend line 3 of the order to reflect the correct quantity. | Review | — | |
| 11 | v2 · glossary-5 | **Ira** — Quartz DRI is Ali. | Ali is designated as the DRI for the Quartz project. | Review | — | |
| 12 | v2 · english-6 | **Riya** — I will update the design brief by 2028-03-03. | Riya will update the design brief. | Clear | dates | |
| 13 | v2 · glossary-6 | **Riya** — The Pine DRI will update the design brief by 2028-03-03 | Update the Pine design brief. | Clear | dates | |
| 14 | v2 · dev-year_boundary | **Toni** — Will the lab be open then? | Will the lab be open on the day the proofs are shipped? | Review | — | |
| 15 | v2 · decisions-5 | **Ali** — We agreed to use Quartz for the pricing sheet. | The team decided to use Quartz for the pricing sheet. | Review | — | |
| 16 | v2 · long-5 | **Ali** — Who has the latest pricing sheet? | Who is responsible for the latest pricing sheet? | Review | — | |
| 17 | v2 · dev-hinglish_deadline | **Jai** — Main kal tak saare stalls ki list bhej dunga, pakka. | Jai will provide the list of all stall numbers. | Review | dates | |
| 18 | v2 · dev-date_scope | **Kavi** — The festival starts on 2030-01-10. I'll arrange the lights beforehand, no deadline agreed. | Kavi will arrange the festival lights. | Review | dates, negation | |
| 19 | v2 · dev-delegated | **Ari** — Sol, please upload the sound check by 2030-01-03. | Sol to upload the sound check. | Review | dates | |
| 20 | v2 · dev-numeric_exception | **Max** — I will amend line 3 on the order. | Max will update line 3 of the order. | Review | — | |

## What to check

- Rows 4 and 8 both substitute Ira for the first person. Only row 4 loses a deadline.
- Row 9 strengthens a tentative offer. Review the condition, the degree of commitment and the lost disclaimer.
- Row 13 drops a role. The current omission categories miss that detail.
- Row 16 changes a question about possession into one about responsibility.
- Row 18 omits the festival date. Decide whether that contextual date belongs in the action rewrite.

Source runs in the local evals/results folder — V1 at `2026-12-28T13-44-26-508161Z` and V2 at `2026-12-28T13-54-25-907491Z`.
