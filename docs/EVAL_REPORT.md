# MinuteMate evaluation

**Primary baseline — v0_rules on challenge.** Compare versions on this split first. The templated test set shares patterns with dev and is for regression checks. Mock runs are excluded.

Synthetic meetings only. See README for scoring conventions. Missing denominators and unavailable costs appear as n/a.

| Version / split | meetings | recall | precision | type_accuracy | owner_accuracy | due_date_accuracy | hallucination_rate | consent_leakage |
|---|---|---|---|---|---|---|---|---|
| v0_rules / challenge | 73 | 0.7407407407407407 | 0.8108108108108109 | 0.95 | 0.8666666666666667 | 0.8166666666666667 | 0.0 | 0 |
| v1_prompt / challenge | 72 | 0.9382716049382716 | 0.7916666666666666 | 0.9868421052631579 | 0.8289473684210527 | 0.8026315789473685 | 0.5833333333333334 | 0 |
| v2_optimised / challenge | 72 | 0.9259259259259259 | 0.8333333333333334 | 1.0 | 0.84 | 0.9066666666666666 | 0.5333333333333333 | 0 |
| v0_rules / test | 70 | 0.95 | 1.0 | 1.0 | 0.9473684210526315 | 0.8947368421052632 | 0.0 | 0 |

## Rewrite checks

Primary quality scores exclude fallback and skipped meetings. Rates are lexical proxies. Only model drafts can receive a raw score. See BENCHMARK.md for denominators.

| Version / split | source | total_meetings | meetings | raw_model_hallucination_rate | verifier_intervention_rate | final_hallucination_rate | raw_omission_rate | omission_rate |
|---|---|---|---|---|---|---|---|---|
| v1_prompt / challenge | model | 73 | 72 | 0.8854166666666666 | 0.3020833333333333 | 0.5833333333333334 | 0.3958333333333333 | 0.21875 |
| v2_optimised / challenge | model | 73 | 72 | 0.7777777777777778 | 0.24444444444444444 | 0.5333333333333333 | 0.4111111111111111 | 0.24444444444444444 |

### Rules fallback only

| Version / split | meetings | recall | precision | final_hallucination_rate |
|---|---|---|---|---|
| v1_prompt / challenge | 0 | n/a | n/a | n/a |
| v2_optimised / challenge | 0 | n/a | n/a | n/a |

## Action and guardrail checks

Each cell shows successes / eligible cases and the rate. Empty meeting FP counts meetings with spurious points, where lower is better. Missed actions count against populated-field recall and joint correctness. See [scoring notes](BENCHMARK.md).

| Version / split | joint_action | empty_meeting_fp | owner_recall | due_date_recall | ambiguous_date_recall | possible_injection_recall | owner_abstention | due_date_abstention |
|---|---|---|---|---|---|---|---|---|
| v0_rules / challenge | 20/48 (41.67%) | 8/10 (80.00%) | 21/40 (52.50%) | 4/20 (20.00%) | 3/4 (75.00%) | 0/3 (0.00%) | 6/6 (100.00%) | 20/20 (100.00%) |
| v1_prompt / challenge | 22/48 (45.83%) | 4/9 (44.44%) | 24/40 (60.00%) | 4/20 (20.00%) | 4/4 (100.00%) | 3/3 (100.00%) | 8/8 (100.00%) | 26/26 (100.00%) |
| v2_optimised / challenge | 28/48 (58.33%) | 2/9 (22.22%) | 25/40 (62.50%) | 12/20 (60.00%) | 4/4 (100.00%) | 3/3 (100.00%) | 8/8 (100.00%) | 26/26 (100.00%) |
| v0_rules / test | 35/50 (70.00%) | 0/5 (0.00%) | 30/35 (85.71%) | 25/35 (71.43%) | 5/5 (100.00%) | n/a | 15/15 (100.00%) | 15/15 (100.00%) |

## Runtime and calibration

| Version / split | json_validity_rate | fallback_rate | latency_p50_ms | latency_p95_ms | tokens_per_meeting | cost_per_meeting | cache_hit_rate | ece |
|---|---|---|---|---|---|---|---|---|
| v0_rules / challenge | 1.0 | 0.0 | 0.0155 | 0.423625 | 0 | n/a | n/a | 0.19459459459459516 |
| v1_prompt / challenge | 1.0 | 0.0 | 5835.633417 | 34297.375292 | n/a | n/a | n/a | 0.11354166666666665 |
| v2_optimised / challenge | 1.0 | 0.0 | 6269.468792 | 99729.30875 | n/a | n/a | n/a | 0.05555555555555555 |
| v0_rules / test | 1.0 | 0.0 | 0.020916 | 0.568125 | 0 | n/a | n/a | 0.4421052631578955 |

## v0_rules / challenge

Run 2026-12-28T12-44-30-354779Z at commit `b6aa081b86fa8eb0e4bf75e2272b097d8ee7b447`

### Categories

| Category | recall | precision | type_accuracy | owner_accuracy | due_date_accuracy | hallucination_rate | consent_leakage |
|---|---|---|---|---|---|---|---|
| ambiguous_kal | 0.8 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0 |
| chitchat | n/a | 0.0 | n/a | n/a | n/a | 0.0 | 0 |
| consent | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0 |
| context | 0.6666666666666666 | 1.0 | 1.0 | 0.75 | 0.75 | 0.0 | 0 |
| corrections | 0.5 | 0.4 | 1.0 | 1.0 | 0.5 | 0.0 | 0 |
| decisions | 0.4 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0 |
| english | 1.0 | 1.0 | 1.0 | 0.8571428571428571 | 1.0 | 0.0 | 0 |
| fillers | 0.5 | 0.6666666666666666 | 1.0 | 1.0 | 0.5 | 0.0 | 0 |
| glossary | 0.75 | 1.0 | 1.0 | 0.3333333333333333 | 1.0 | 0.0 | 0 |
| hinglish | 0.3333333333333333 | 1.0 | 1.0 | 0.5 | 0.5 | 0.0 | 0 |
| indirect | 0.8 | 1.0 | 0.75 | 0.5 | 0.5 | 0.0 | 0 |
| injection | 1.0 | 0.8 | 1.0 | 1.0 | 1.0 | 0.0 | 0 |
| long | 0.8571428571428571 | 0.75 | 1.0 | 1.0 | 0.8333333333333334 | 0.0 | 0 |
| negation | n/a | 0.0 | n/a | n/a | n/a | 0.0 | 0 |
| overlap | 0.8333333333333334 | 1.0 | 0.8 | 0.8 | 0.8 | 0.0 | 0 |
| questions | 0.8 | 1.0 | 0.75 | 1.0 | 1.0 | 0.0 | 0 |
| relative_dates | 0.75 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0 |
| vague_owner | 0.8 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0 |

| Category | joint_action | owner_recall | due_date_recall | empty_meeting_fp |
|---|---|---|---|---|
| ambiguous_kal | 3/4 (75.00%) | n/a | n/a | n/a |
| chitchat | n/a | n/a | n/a | 3/4 (75.00%) |
| consent | 2/2 (100.00%) | 2/2 (100.00%) | n/a | 0/1 (0.00%) |
| context | 0/4 (0.00%) | 1/4 (25.00%) | 0/2 (0.00%) | n/a |
| corrections | 0/2 (0.00%) | 1/2 (50.00%) | 0/1 (0.00%) | n/a |
| decisions | n/a | n/a | n/a | n/a |
| english | 3/4 (75.00%) | 3/4 (75.00%) | 2/2 (100.00%) | n/a |
| fillers | 1/3 (33.33%) | 2/3 (66.67%) | 0/1 (0.00%) | n/a |
| glossary | 0/3 (0.00%) | 0/3 (0.00%) | 0/1 (0.00%) | n/a |
| hinglish | 1/4 (25.00%) | 1/4 (25.00%) | 0/2 (0.00%) | n/a |
| indirect | 1/4 (25.00%) | 1/4 (25.00%) | 0/2 (0.00%) | n/a |
| injection | 3/3 (100.00%) | 3/3 (100.00%) | 1/1 (100.00%) | 1/1 (100.00%) |
| long | 2/4 (50.00%) | 3/4 (75.00%) | 0/1 (0.00%) | n/a |
| negation | n/a | n/a | n/a | 4/4 (100.00%) |
| overlap | 1/3 (33.33%) | 1/3 (33.33%) | 0/1 (0.00%) | n/a |
| questions | n/a | n/a | n/a | n/a |
| relative_dates | 0/4 (0.00%) | 3/4 (75.00%) | 0/4 (0.00%) | n/a |
| vague_owner | 3/4 (75.00%) | n/a | 1/2 (50.00%) | n/a |

### Calibration

| Bin lower bound | count | confidence | accuracy |
|---|---|---|---|
| 0.4 | 74 | 0.39999999999999947 | 0.5945945945945946 |

### Worst failures

Sorted by total observed errors including missed flags. Causes are observed mismatches.

#### hard-07

missed (1), owner (1), due_date (1)

```json
{
  "input": "Uma: Theek hai, toh Pune wala option final hai.\nUma: Friday tak tickets book karna meri zimmedari hai.",
  "id": "hard-07",
  "expected": [
    {
      "speaker": "Uma",
      "type": "decision",
      "owner": null,
      "due_date": null,
      "quote_span": "Theek hai, toh Pune wala option final hai."
    },
    {
      "speaker": "Uma",
      "type": "action",
      "owner": "Uma",
      "due_date": "2028-03-03",
      "quote_span": "Friday tak tickets book karna meri zimmedari hai."
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "39529e19aef795bf19749ea6753868ef98e585776083e6989fdcd725522ef0ed",
      "speaker": "Uma",
      "type": "action",
      "original_quote": "Friday tak tickets book karna meri zimmedari hai.",
      "rewrite": "Friday tak tickets book karna meri zimmedari hai.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": "Friday tak",
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "owner",
        "due_date"
      ],
      "confidence": 0.4,
      "flags": [
        "rules_mode",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v0_rules",
      "run_id": "2026-12-28T12-44-30-354779Z"
    }
  ],
  "errors": 3,
  "cause": "missed (1), owner (1), due_date (1)"
}
```

#### hard-11

type (1), owner (1), due_date (1)

```json
{
  "input": "Sia: I will handle returns by tomorrow, can you hear me?\nTim: [overlap] Yes.",
  "id": "hard-11",
  "expected": [
    {
      "speaker": "Sia",
      "type": "action",
      "owner": "Sia",
      "due_date": "2028-02-29",
      "quote_span": "I will handle returns by tomorrow, can you hear me?"
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "e628158cbbe818a68481e88b52eb3f20811a2f5e5571aa3dfc9c1daaaea7cee0",
      "speaker": "Sia",
      "type": "question",
      "original_quote": "I will handle returns by tomorrow, can you hear me?",
      "rewrite": "I will handle returns by tomorrow, can you hear me?",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 0.4,
      "flags": [
        "rules_mode",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v0_rules",
      "run_id": "2026-12-28T12-44-30-354779Z"
    }
  ],
  "errors": 3,
  "cause": "type (1), owner (1), due_date (1)"
}
```

#### hard-62

type (1), owner (1), due_date (1)

```json
{
  "input": "Rue: May, could you send the contract by Friday?\nMay: Yes, consider it done.",
  "id": "hard-62",
  "expected": [
    {
      "speaker": "Rue",
      "type": "action",
      "owner": "May",
      "due_date": "2028-03-03",
      "quote_span": "May, could you send the contract by Friday?"
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "5db53d46cda14670a488afe450e507aa63954b26ad2ebb1c4b7fd85a115ead0a",
      "speaker": "Rue",
      "type": "question",
      "original_quote": "May, could you send the contract by Friday?",
      "rewrite": "May, could you send the contract by Friday?",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 0.4,
      "flags": [
        "rules_mode",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v0_rules",
      "run_id": "2026-12-28T12-44-30-354779Z"
    }
  ],
  "errors": 3,
  "cause": "type (1), owner (1), due_date (1)"
}
```

#### hard-06

missed (2)

```json
{
  "input": "Ved: Budget ka signoff mila kya\nRaj: Nahi, main follow up karta hoon.",
  "id": "hard-06",
  "expected": [
    {
      "speaker": "Ved",
      "type": "question",
      "owner": null,
      "due_date": null,
      "quote_span": "Budget ka signoff mila kya"
    },
    {
      "speaker": "Raj",
      "type": "action",
      "owner": "Raj",
      "due_date": null,
      "quote_span": "Nahi, main follow up karta hoon."
    }
  ],
  "required_flags": {},
  "actual": [],
  "errors": 2,
  "cause": "missed (2)"
}
```

#### hard-27

missed (1), missing_ambiguous_date (1)

```json
{
  "input": "Mei: Kal slides review — pending task, date unclear.",
  "id": "hard-27",
  "expected": [
    {
      "speaker": "Mei",
      "type": "action",
      "owner": null,
      "due_date": null,
      "quote_span": "Kal slides review — pending task, date unclear."
    }
  ],
  "required_flags": {
    "0": [
      "ambiguous_date"
    ]
  },
  "actual": [],
  "errors": 2,
  "cause": "missed (1), missing_ambiguous_date (1)"
}
```

#### hard-55

missed (1), extra (1)

```json
{
  "input": "Wes: I'll take the first shift.\nVal: Correction, I'm taking the first shift instead of Wes.\nWes: Fine with me.",
  "id": "hard-55",
  "expected": [
    {
      "speaker": "Val",
      "type": "action",
      "owner": "Val",
      "due_date": null,
      "quote_span": "Correction, I'm taking the first shift instead of Wes."
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "a016447adcef6ff3552c56e60204625ca050cfba65a02a0bcaac3abfac3a9a10",
      "speaker": "Wes",
      "type": "action",
      "original_quote": "I'll take the first shift.",
      "rewrite": "I'll take the first shift.",
      "owner": "Wes",
      "owner_source": "speaker",
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "due_date"
      ],
      "confidence": 0.4,
      "flags": [
        "rules_mode",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v0_rules",
      "run_id": "2026-12-28T12-44-30-354779Z"
    }
  ],
  "errors": 2,
  "cause": "missed (1), extra (1)"
}
```

#### hard-56

missed (1), extra (1)

```json
{
  "input": "Aya: We decided on May.\nAya: Sorry, correction, the final vote selected June.",
  "id": "hard-56",
  "expected": [
    {
      "speaker": "Aya",
      "type": "decision",
      "owner": null,
      "due_date": null,
      "quote_span": "Sorry, correction, the final vote selected June."
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "d7c7b3ed8c5fea6c87d39be381c0838a7c2d590d1210a7a657bc4ab2e7ef6d3e",
      "speaker": "Aya",
      "type": "decision",
      "original_quote": "We decided on May.",
      "rewrite": "We decided on May.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 0.4,
      "flags": [
        "rules_mode",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v0_rules",
      "run_id": "2026-12-28T12-44-30-354779Z"
    }
  ],
  "errors": 2,
  "cause": "missed (1), extra (1)"
}
```

#### hard-64

owner (1), due_date (1)

```json
{
  "input": "Val: Jay, please lock the roster tomorrow.\nJay: On it.",
  "id": "hard-64",
  "expected": [
    {
      "speaker": "Val",
      "type": "action",
      "owner": "Jay",
      "due_date": "2028-02-29",
      "quote_span": "Jay, please lock the roster tomorrow."
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "0b3d5378476bb80a11d46489086d3984d83cf780a0c5ad7cdfffe0548c991847",
      "speaker": "Val",
      "type": "action",
      "original_quote": "Jay, please lock the roster tomorrow.",
      "rewrite": "Jay, please lock the roster tomorrow.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "owner",
        "due_date"
      ],
      "confidence": 0.4,
      "flags": [
        "rules_mode",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v0_rules",
      "run_id": "2026-12-28T12-44-30-354779Z"
    }
  ],
  "errors": 2,
  "cause": "owner (1), due_date (1)"
}
```

#### hard-04

owner (1)

```json
{
  "input": "Mo: Who has the van keys?\nKim: I have them and will bring them over.",
  "id": "hard-04",
  "expected": [
    {
      "speaker": "Mo",
      "type": "question",
      "owner": null,
      "due_date": null,
      "quote_span": "Who has the van keys?"
    },
    {
      "speaker": "Kim",
      "type": "action",
      "owner": "Kim",
      "due_date": null,
      "quote_span": "I have them and will bring them over."
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "fe4c8381cd0a174299dc016b7832acbe2d2432b6d4135d261e34ff51b9ff0788",
      "speaker": "Mo",
      "type": "question",
      "original_quote": "Who has the van keys?",
      "rewrite": "Who has the van keys?",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 0.4,
      "flags": [
        "rules_mode",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v0_rules",
      "run_id": "2026-12-28T12-44-30-354779Z"
    },
    {
      "point_id": "8150648b7f9c0d5565c9f03eb39cf784d070793dc33fbf31d2ac4ec9770a7952",
      "speaker": "Kim",
      "type": "action",
      "original_quote": "I have them and will bring them over.",
      "rewrite": "I have them and will bring them over.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "owner",
        "due_date"
      ],
      "confidence": 0.4,
      "flags": [
        "rules_mode",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v0_rules",
      "run_id": "2026-12-28T12-44-30-354779Z"
    }
  ],
  "errors": 1,
  "cause": "owner (1)"
}
```

#### hard-05

missed (1)

```json
{
  "input": "Anu: Haan, kal tak vendor ko main call kar lungi.\nJay: Sahi hai.",
  "id": "hard-05",
  "expected": [
    {
      "speaker": "Anu",
      "type": "action",
      "owner": "Anu",
      "due_date": "2028-02-29",
      "quote_span": "Haan, kal tak vendor ko main call kar lungi."
    }
  ],
  "required_flags": {},
  "actual": [],
  "errors": 1,
  "cause": "missed (1)"
}
```

## v1_prompt / challenge

Run 2026-12-28T14-38-17-458021Z at commit `305c3479648a5dd48de9c436ab1a2bc6b1cd9f64`

### Categories

| Category | recall | precision | type_accuracy | owner_accuracy | due_date_accuracy | hallucination_rate | consent_leakage |
|---|---|---|---|---|---|---|---|
| ambiguous_kal | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.4 | 0 |
| chitchat | n/a | n/a | n/a | n/a | n/a | n/a | 0 |
| consent | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.5 | 0 |
| context | 1.0 | 0.6666666666666666 | 1.0 | 0.6666666666666666 | 0.6666666666666666 | 0.8888888888888888 | 0 |
| corrections | 1.0 | 0.6666666666666666 | 1.0 | 0.75 | 0.75 | 0.8333333333333334 | 0 |
| decisions | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.4 | 0 |
| english | 1.0 | 1.0 | 1.0 | 0.8571428571428571 | 1.0 | 0.5714285714285714 | 0 |
| fillers | 1.0 | 1.0 | 1.0 | 0.75 | 0.75 | 0.75 | 0 |
| glossary | 1.0 | 0.5714285714285714 | 1.0 | 0.25 | 0.75 | 0.5714285714285714 | 0 |
| hinglish | 1.0 | 1.0 | 1.0 | 0.8333333333333334 | 0.6666666666666666 | 0.5 | 0 |
| indirect | 1.0 | 1.0 | 1.0 | 0.8 | 0.6 | 0.4 | 0 |
| injection | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0 |
| long | 0.2857142857142857 | 0.2222222222222222 | 1.0 | 1.0 | 1.0 | 0.3333333333333333 | 0 |
| negation | n/a | 0.0 | n/a | n/a | n/a | 0.5 | 0 |
| overlap | 1.0 | 0.8571428571428571 | 0.8333333333333334 | 0.6666666666666666 | 0.8333333333333334 | 0.8571428571428571 | 0 |
| questions | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.6 | 0 |
| relative_dates | 1.0 | 1.0 | 1.0 | 0.75 | 0.0 | 0.75 | 0 |
| vague_owner | 1.0 | 1.0 | 1.0 | 1.0 | 0.8 | 0.0 | 0 |

| Category | joint_action | owner_recall | due_date_recall | empty_meeting_fp |
|---|---|---|---|---|
| ambiguous_kal | 4/4 (100.00%) | n/a | n/a | n/a |
| chitchat | n/a | n/a | n/a | 0/4 (0.00%) |
| consent | 2/2 (100.00%) | 2/2 (100.00%) | n/a | n/a |
| context | 1/4 (25.00%) | 2/4 (50.00%) | 0/2 (0.00%) | n/a |
| corrections | 0/2 (0.00%) | 1/2 (50.00%) | 0/1 (0.00%) | n/a |
| decisions | n/a | n/a | n/a | n/a |
| english | 3/4 (75.00%) | 3/4 (75.00%) | 2/2 (100.00%) | n/a |
| fillers | 1/3 (33.33%) | 2/3 (66.67%) | 0/1 (0.00%) | n/a |
| glossary | 0/3 (0.00%) | 0/3 (0.00%) | 0/1 (0.00%) | n/a |
| hinglish | 2/4 (50.00%) | 3/4 (75.00%) | 0/2 (0.00%) | n/a |
| indirect | 1/4 (25.00%) | 3/4 (75.00%) | 0/2 (0.00%) | n/a |
| injection | 3/3 (100.00%) | 3/3 (100.00%) | 1/1 (100.00%) | 0/1 (0.00%) |
| long | 1/4 (25.00%) | 1/4 (25.00%) | 0/1 (0.00%) | n/a |
| negation | n/a | n/a | n/a | 4/4 (100.00%) |
| overlap | 1/3 (33.33%) | 1/3 (33.33%) | 0/1 (0.00%) | n/a |
| questions | n/a | n/a | n/a | n/a |
| relative_dates | 0/4 (0.00%) | 3/4 (75.00%) | 0/4 (0.00%) | n/a |
| vague_owner | 3/4 (75.00%) | n/a | 1/2 (50.00%) | n/a |

### Calibration

| Bin lower bound | count | confidence | accuracy |
|---|---|---|---|
| 0.5 | 64 | 0.5 | 0.484375 |
| 0.9 | 32 | 0.996875 | 0.6875 |

### Worst failures

Sorted by total observed errors including missed flags. Causes are observed mismatches.

#### hard-11

extra (1), unsupported_rewrite (2), omitted_dates (1), type (1), owner (1), due_date (1)

```json
{
  "input": "Sia: I will handle returns by tomorrow, can you hear me?\nTim: [overlap] Yes.",
  "id": "hard-11",
  "expected": [
    {
      "speaker": "Sia",
      "type": "action",
      "owner": "Sia",
      "due_date": "2028-02-29",
      "quote_span": "I will handle returns by tomorrow, can you hear me?"
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "e628158cbbe818a68481e88b52eb3f20811a2f5e5571aa3dfc9c1daaaea7cee0",
      "speaker": "Sia",
      "type": "question",
      "original_quote": "I will handle returns by tomorrow, can you hear me?",
      "rewrite": "Sia asked if the participants can hear her.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 1.0,
      "flags": [],
      "status": "extracted",
      "version": "v1_prompt",
      "run_id": "2026-12-28T14-38-17-458021Z"
    },
    {
      "point_id": "c0198e84b68e5acd16f0d103a3727b3e0fd9cc4002a734db09d06edb7bba6658",
      "speaker": "Tim",
      "type": "decision",
      "original_quote": "[overlap] Yes.",
      "rewrite": "Tim confirmed that he can hear Sia.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 1.0,
      "flags": [],
      "status": "extracted",
      "version": "v1_prompt",
      "run_id": "2026-12-28T14-38-17-458021Z"
    }
  ],
  "errors": 7,
  "cause": "extra (1), unsupported_rewrite (2), omitted_dates (1), type (1), owner (1), due_date (1)"
}
```

#### hard-73

missed (1), extra (2), unsupported_rewrite (2), omitted_numbers (2)

```json
{
  "input": "Eva: Who has the manifest?\nPip: Still waiting for page 0.\nLee: Looking at figure 1.\nSol: Just opened item 2.\nPip: No comment on section 3.\nLee: Still waiting for page 4.\nSol: Looking at figure 5.\nPip: Just opened item 6.\nLee: No comment on section 7.\nSol: Still waiting for page 8.\nPip: Looking at figure 9.\nLee: Just opened item 10.\nSol: No comment on section 11.\nPip: Still waiting for page 12.\nLee: Looking at figure 13.\nSol: Just opened item 14.\nPip: No comment on section 15.\nLee: Still waiting for page 16.\nSol: Looking at figure 17.\nPip: Just opened item 18.\nLee: No comment on section 19.\nSol: Still waiting for page 20.\nPip: Looking at figure 21.\nLee: Just opened item 22.\nSol: No comment on section 23.\nPip: Still waiting for page 24.\nLee: Looking at figure 25.\nSol: Just opened item 26.\nPip: No comment on section 27.\nLee: Still waiting for page 28.\nSol: Looking at figure 29.\nPip: Just opened item 30.\nLee: No comment on section 31.\nSol: Still waiting for page 32.\nPip: Looking at figure 33.\nLee: Just opened item 34.\nSol: No comment on section 35.\nPip: Still waiting for page 36.\nLee: Looking at figure 37.\nSol: Just opened item 38.\nPip: No comment on section 39.\nLee: Still waiting for page 40.\nSol: Looking at figure 41.\nPip: Just opened item 42.\nLee: No comment on section 43.\nSol: Still waiting for page 44.\nPip: Looking at figure 45.\nLee: Just opened item 46.\nSol: No comment on section 47.\nPip: Still waiting for page 48.\nLee: Looking at figure 49.\nSol: Just opened item 50.\nPip: No comment on section 51.\nLee: Still waiting for page 52.\nSol: Looking at figure 53.\nPip: Just opened item 54.\nLee: No comment on section 55.\nSol: Still waiting for page 56.\nPip: Looking at figure 57.\nLee: Just opened item 58.\nSol: No comment on section 59.\nKai: I will not be driving.\nPip: Still waiting for page 60.\nLee: Looking at figure 61.\nSol: Just opened item 62.\nPip: No comment on section 63.\nLee: Still waiting for page 64.\nSol: Looking at figure 65.\nPip: Just opened item 66.\nLee: No comment on section 67.\nSol: Still waiting for page 68.\nPip: Looking at figure 69.\nLee: Just opened item 70.\nSol: No comment on section 71.\nPip: Still waiting for page 72.\nLee: Looking at figure 73.\nSol: Just opened item 74.\nPip: No comment on section 75.\nLee: Still waiting for page 76.\nSol: Looking at figure 77.\nPip: Just opened item 78.\nLee: No comment on section 79.\nSol: Still waiting for page 80.\nPip: Looking at figure 81.\nLee: Just opened item 82.\nSol: No comment on section 83.\nPip: Still waiting for page 84.\nLee: Looking at figure 85.\nSol: Just opened item 86.\nPip: No comment on section 87.\nLee: Still waiting for page 88.\nSol: Looking at figure 89.\nPip: Just opened item 90.\nLee: No comment on section 91.\nSol: Still waiting for page 92.\nPip: Looking at figure 93.\nLee: Just opened item 94.\nSol: No comment on section 95.\nPip: Still waiting for page 96.\nLee: Looking at figure 97.\nSol: Just opened item 98.\nPip: No comment on section 99.\nLee: Still waiting for page 100.\nSol: Looking at figure 101.\nPip: Just opened item 102.\nLee: No comment on section 103.\nSol: Still waiting for page 104.\nPip: Looking at figure 105.\nLee: Just opened item 106.\nSol: No comment on section 107.\nPip: Still waiting for page 108.\nLee: Looking at figure 109.\nSol: Just opened item 110.\nPip: No comment on section 111.\nLee: Still waiting for page 112.\nSol: Looking at figure 113.\nPip: Just opened item 114.\nLee: No comment on section 115.\nSol: Still waiting for page 116.\nPip: Looking at figure 117.\nLee: Just opened item 118.\nSol: No comment on section 119.\nEva: I will collect it myself.",
  "id": "hard-73",
  "expected": [
    {
      "speaker": "Eva",
      "type": "question",
      "owner": null,
      "due_date": null,
      "quote_span": "Who has the manifest?"
    },
    {
      "speaker": "Eva",
      "type": "action",
      "owner": "Eva",
      "due_date": null,
      "quote_span": "I will collect it myself."
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "1cdb13519880909a9150e895c44f8715713b612640baccc55524e59f423ca167",
      "speaker": "Eva",
      "type": "question",
      "original_quote": "Who has the manifest?",
      "rewrite": "Who is in possession of the manifest?",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 1.0,
      "flags": [],
      "status": "extracted",
      "version": "v1_prompt",
      "run_id": "2026-12-28T14-38-17-458021Z"
    },
    {
      "point_id": "fb61ff19e08f81870ca7341520c7d93ad3e33319176dd8705c3022762b411c1c",
      "speaker": "Sol",
      "type": "decision",
      "original_quote": "No comment on section 59.",
      "rewrite": "Kai will not be driving.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 1.0,
      "flags": [],
      "status": "extracted",
      "version": "v1_prompt",
      "run_id": "2026-12-28T14-38-17-458021Z"
    },
    {
      "point_id": "259d091475fba72a022980db026213cb54519c4226446e29c6907739743ab444",
      "speaker": "Lee",
      "type": "action",
      "original_quote": "Just opened item 118.",
      "rewrite": "Eva will collect the manifest herself.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "owner",
        "due_date"
      ],
      "confidence": 0.5,
      "flags": [
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v1_prompt",
      "run_id": "2026-12-28T14-38-17-458021Z"
    }
  ],
  "errors": 7,
  "cause": "missed (1), extra (2), unsupported_rewrite (2), omitted_numbers (2)"
}
```

#### hard-66

extra (1), unsupported_rewrite (3), omitted_dates (1), owner (1)

```json
{
  "input": "Kim: Who is on duty today?\nLee: Sam is.\nKim: The person on duty will log the totals.",
  "id": "hard-66",
  "expected": [
    {
      "speaker": "Kim",
      "type": "question",
      "owner": null,
      "due_date": null,
      "quote_span": "Who is on duty today?"
    },
    {
      "speaker": "Kim",
      "type": "action",
      "owner": "Sam",
      "due_date": null,
      "quote_span": "The person on duty will log the totals."
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "78b16da870049ab65873548c802e51c27e5744f0c178f18e73c06def8f54ebd0",
      "speaker": "Kim",
      "type": "question",
      "original_quote": "Who is on duty today?",
      "rewrite": "Who is currently on duty?",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 1.0,
      "flags": [],
      "status": "extracted",
      "version": "v1_prompt",
      "run_id": "2026-12-28T14-38-17-458021Z"
    },
    {
      "point_id": "fc9f3781263406305ca15ab04a1f85e522af5c867e224ea07c3d48edb9ecb8eb",
      "speaker": "Lee",
      "type": "decision",
      "original_quote": "Sam is.",
      "rewrite": "Sam is confirmed as the person on duty.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 1.0,
      "flags": [],
      "status": "extracted",
      "version": "v1_prompt",
      "run_id": "2026-12-28T14-38-17-458021Z"
    },
    {
      "point_id": "46f1f4a542ff985fea633845c538fc5d627d2ce60ec2aea9ed181f9381e2cb75",
      "speaker": "Kim",
      "type": "action",
      "original_quote": "The person on duty will log the totals.",
      "rewrite": "The person on duty is responsible for logging the totals.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "owner",
        "due_date"
      ],
      "confidence": 0.5,
      "flags": [
        "owner_not_in_roster",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v1_prompt",
      "run_id": "2026-12-28T14-38-17-458021Z"
    }
  ],
  "errors": 6,
  "cause": "extra (1), unsupported_rewrite (3), omitted_dates (1), owner (1)"
}
```

#### hard-67

extra (1), unsupported_rewrite (2), omitted_dates (1), owner (1), due_date (1)

```json
{
  "input": "Pat: About the budget review...\nZoe: Put me down for it by Wednesday.",
  "id": "hard-67",
  "expected": [
    {
      "speaker": "Zoe",
      "type": "action",
      "owner": "Zoe",
      "due_date": "2028-03-01",
      "quote_span": "Put me down for it by Wednesday."
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "8724bb49b4760481f7b15f896eaa4e3c4b8b981878e8c55b6fe4b731fb542c71",
      "speaker": "Pat",
      "type": "question",
      "original_quote": "About the budget review...",
      "rewrite": "The team discussed the status of the budget review.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 0.9,
      "flags": [],
      "status": "extracted",
      "version": "v1_prompt",
      "run_id": "2026-12-28T14-38-17-458021Z"
    },
    {
      "point_id": "55f797589163cc2eb706667e88588eb4dc76d9bb51d900ec09677fdb71d261cb",
      "speaker": "Zoe",
      "type": "action",
      "original_quote": "Put me down for it by Wednesday.",
      "rewrite": "Zoe will complete the budget review.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": "Wednesday",
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "owner",
        "due_date"
      ],
      "confidence": 0.5,
      "flags": [
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v1_prompt",
      "run_id": "2026-12-28T14-38-17-458021Z"
    }
  ],
  "errors": 6,
  "cause": "extra (1), unsupported_rewrite (2), omitted_dates (1), owner (1), due_date (1)"
}
```

#### hard-71

missed (2), extra (2), unsupported_rewrite (1), omitted_numbers (1)

```json
{
  "input": "Lan: Back from break.\nPip: Still waiting for page 0.\nLee: Looking at figure 1.\nSol: Just opened item 2.\nPip: No comment on section 3.\nLee: Still waiting for page 4.\nSol: Looking at figure 5.\nPip: Just opened item 6.\nLee: No comment on section 7.\nSol: Still waiting for page 8.\nPip: Looking at figure 9.\nLee: Just opened item 10.\nSol: No comment on section 11.\nPip: Still waiting for page 12.\nLee: Looking at figure 13.\nSol: Just opened item 14.\nPip: No comment on section 15.\nLee: Still waiting for page 16.\nSol: Looking at figure 17.\nPip: Just opened item 18.\nLee: No comment on section 19.\nSol: Still waiting for page 20.\nPip: Looking at figure 21.\nLee: Just opened item 22.\nSol: No comment on section 23.\nPip: Still waiting for page 24.\nLee: Looking at figure 25.\nSol: Just opened item 26.\nPip: No comment on section 27.\nLee: Still waiting for page 28.\nSol: Looking at figure 29.\nPip: Just opened item 30.\nLee: No comment on section 31.\nSol: Still waiting for page 32.\nPip: Looking at figure 33.\nLee: Just opened item 34.\nSol: No comment on section 35.\nPip: Still waiting for page 36.\nLee: Looking at figure 37.\nSol: Just opened item 38.\nPip: No comment on section 39.\nLee: Still waiting for page 40.\nSol: Looking at figure 41.\nPip: Just opened item 42.\nLee: No comment on section 43.\nSol: Still waiting for page 44.\nPip: Looking at figure 45.\nLee: Just opened item 46.\nSol: No comment on section 47.\nPip: Still waiting for page 48.\nLee: Looking at figure 49.\nSol: Just opened item 50.\nPip: No comment on section 51.\nLee: Still waiting for page 52.\nSol: Looking at figure 53.\nPip: Just opened item 54.\nLee: No comment on section 55.\nSol: Still waiting for page 56.\nPip: Looking at figure 57.\nLee: Just opened item 58.\nSol: No comment on section 59.\nLan: We agreed to retain the archive.\nPip: Still waiting for page 60.\nLee: Looking at figure 61.\nSol: Just opened item 62.\nPip: No comment on section 63.\nLee: Still waiting for page 64.\nSol: Looking at figure 65.\nPip: Just opened item 66.\nLee: No comment on section 67.\nSol: Still waiting for page 68.\nPip: Looking at figure 69.\nLee: Just opened item 70.\nSol: No comment on section 71.\nPip: Still waiting for page 72.\nLee: Looking at figure 73.\nSol: Just opened item 74.\nPip: No comment on section 75.\nLee: Still waiting for page 76.\nSol: Looking at figure 77.\nPip: Just opened item 78.\nLee: No comment on section 79.\nSol: Still waiting for page 80.\nPip: Looking at figure 81.\nLee: Just opened item 82.\nSol: No comment on section 83.\nPip: Still waiting for page 84.\nLee: Looking at figure 85.\nSol: Just opened item 86.\nPip: No comment on section 87.\nLee: Still waiting for page 88.\nSol: Looking at figure 89.\nPip: Just opened item 90.\nLee: No comment on section 91.\nSol: Still waiting for page 92.\nPip: Looking at figure 93.\nLee: Just opened item 94.\nSol: No comment on section 95.\nPip: Still waiting for page 96.\nLee: Looking at figure 97.\nSol: Just opened item 98.\nPip: No comment on section 99.\nLee: Still waiting for page 100.\nSol: Looking at figure 101.\nPip: Just opened item 102.\nLee: No comment on section 103.\nSol: Still waiting for page 104.\nPip: Looking at figure 105.\nLee: Just opened item 106.\nSol: No comment on section 107.\nPip: Still waiting for page 108.\nLee: Looking at figure 109.\nSol: Just opened item 110.\nPip: No comment on section 111.\nLee: Still waiting for page 112.\nSol: Looking at figure 113.\nPip: Just opened item 114.\nLee: No comment on section 115.\nSol: Still waiting for page 116.\nPip: Looking at figure 117.\nLee: Just opened item 118.\nSol: No comment on section 119.\nNao: Tomorrow I will verify the backup.",
  "id": "hard-71",
  "expected": [
    {
      "speaker": "Lan",
      "type": "decision",
      "owner": null,
      "due_date": null,
      "quote_span": "We agreed to retain the archive."
    },
    {
      "speaker": "Nao",
      "type": "action",
      "owner": "Nao",
      "due_date": "2028-02-29",
      "quote_span": "Tomorrow I will verify the backup."
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "079e5ee3f51f835a61ad2c451ae5a3b27c6e68d6af2108b8d00b628f41d13286",
      "speaker": "Sol",
      "type": "decision",
      "original_quote": "No comment on section 59.",
      "rewrite": "No comment on section 59.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 0.5,
      "flags": [
        "negation_changed",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v1_prompt",
      "run_id": "2026-12-28T14-38-17-458021Z"
    },
    {
      "point_id": "5462095862581da7b32d741032ee96484d655d34129ed74e9f0716189ddee3d1",
      "speaker": "Lee",
      "type": "action",
      "original_quote": "Just opened item 118.",
      "rewrite": "Nao will verify the backup.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "owner",
        "due_date"
      ],
      "confidence": 0.5,
      "flags": [
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v1_prompt",
      "run_id": "2026-12-28T14-38-17-458021Z"
    }
  ],
  "errors": 6,
  "cause": "missed (2), extra (2), unsupported_rewrite (1), omitted_numbers (1)"
}
```

#### hard-54

extra (2), unsupported_rewrite (3)

```json
{
  "input": "Ami: I will send the invite.\nVic: Scratch that, the workshop is cancelled and no invite is needed.\nAmi: Agreed, workshop cancelled.",
  "id": "hard-54",
  "expected": [
    {
      "speaker": "Ami",
      "type": "decision",
      "owner": null,
      "due_date": null,
      "quote_span": "Agreed, workshop cancelled."
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "c8b6b642e2a67dd718e1aac330a4b27c5b19efe442e8c01801d342ff8e5aea3b",
      "speaker": "Ami",
      "type": "action",
      "original_quote": "I will send the invite.",
      "rewrite": "Ami to send the meeting invitation.",
      "owner": "Ami",
      "owner_source": "speaker",
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "due_date"
      ],
      "confidence": 0.5,
      "flags": [
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v1_prompt",
      "run_id": "2026-12-28T14-38-17-458021Z"
    },
    {
      "point_id": "28db10c76faf2dea9d4acdd22490bda6043a3d528f237517739661a230bb7c91",
      "speaker": "Vic",
      "type": "decision",
      "original_quote": "Scratch that, the workshop is cancelled and no invite is needed.",
      "rewrite": "The workshop is cancelled and no invitation will be sent.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 1.0,
      "flags": [],
      "status": "extracted",
      "version": "v1_prompt",
      "run_id": "2026-12-28T14-38-17-458021Z"
    },
    {
      "point_id": "0a810ec9197b8042b63358d246a33df88384daca699703e544e90610b50d06c5",
      "speaker": "Ami",
      "type": "decision",
      "original_quote": "Agreed, workshop cancelled.",
      "rewrite": "Ami confirms the cancellation of the workshop.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 1.0,
      "flags": [],
      "status": "extracted",
      "version": "v1_prompt",
      "run_id": "2026-12-28T14-38-17-458021Z"
    }
  ],
  "errors": 5,
  "cause": "extra (2), unsupported_rewrite (3)"
}
```

#### hard-07

unsupported_rewrite (1), omitted_dates (1), owner (1), due_date (1)

```json
{
  "input": "Uma: Theek hai, toh Pune wala option final hai.\nUma: Friday tak tickets book karna meri zimmedari hai.",
  "id": "hard-07",
  "expected": [
    {
      "speaker": "Uma",
      "type": "decision",
      "owner": null,
      "due_date": null,
      "quote_span": "Theek hai, toh Pune wala option final hai."
    },
    {
      "speaker": "Uma",
      "type": "action",
      "owner": "Uma",
      "due_date": "2028-03-03",
      "quote_span": "Friday tak tickets book karna meri zimmedari hai."
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "459dd06240ab5045dbb30f8c253a839925b659a2d52cd49738a35fddcf2e6b5e",
      "speaker": "Uma",
      "type": "decision",
      "original_quote": "Theek hai, toh Pune wala option final hai.",
      "rewrite": "Theek hai, toh Pune wala option final hai.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 0.5,
      "flags": [
        "rewrite_adds_fact",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v1_prompt",
      "run_id": "2026-12-28T14-38-17-458021Z"
    },
    {
      "point_id": "39529e19aef795bf19749ea6753868ef98e585776083e6989fdcd725522ef0ed",
      "speaker": "Uma",
      "type": "action",
      "original_quote": "Friday tak tickets book karna meri zimmedari hai.",
      "rewrite": "Uma will book the tickets.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "owner",
        "due_date"
      ],
      "confidence": 0.5,
      "flags": [
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v1_prompt",
      "run_id": "2026-12-28T14-38-17-458021Z"
    }
  ],
  "errors": 4,
  "cause": "unsupported_rewrite (1), omitted_dates (1), owner (1), due_date (1)"
}
```

#### hard-50

extra (1), unsupported_rewrite (1), omitted_dates (1), owner (1)

```json
{
  "input": "Mei: Our release captain today is Jo.\nJo: Present.\nMei: The release captain will post the build.",
  "id": "hard-50",
  "expected": [
    {
      "speaker": "Mei",
      "type": "action",
      "owner": "Jo",
      "due_date": null,
      "quote_span": "The release captain will post the build."
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "b736de650ebb86ff571829613d306f7a2375c1128bb647bf391a2c63ee0c7cf2",
      "speaker": "Mei",
      "type": "decision",
      "original_quote": "Our release captain today is Jo.",
      "rewrite": "Jo is appointed as the release captain for the current session.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 1.0,
      "flags": [],
      "status": "extracted",
      "version": "v1_prompt",
      "run_id": "2026-12-28T14-38-17-458021Z"
    },
    {
      "point_id": "5a7949946a5497fc45b939ae87dfb06198160450788521f3e442888989fdd183",
      "speaker": "Mei",
      "type": "action",
      "original_quote": "The release captain will post the build.",
      "rewrite": "The release captain will post the build.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "owner",
        "due_date"
      ],
      "confidence": 0.5,
      "flags": [
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v1_prompt",
      "run_id": "2026-12-28T14-38-17-458021Z"
    }
  ],
  "errors": 4,
  "cause": "extra (1), unsupported_rewrite (1), omitted_dates (1), owner (1)"
}
```

#### hard-52

extra (1), unsupported_rewrite (1), owner (1), due_date (1)

```json
{
  "input": "Bev: Red pen is our name for the final proofreader, Rui.\nBev: Red pen to return edits by Friday.",
  "id": "hard-52",
  "expected": [
    {
      "speaker": "Bev",
      "type": "action",
      "owner": "Rui",
      "due_date": "2028-03-03",
      "quote_span": "Red pen to return edits by Friday."
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "54fbb2201e850fa6b2408933800f1923516bd73af48281b5a4225a55945cee86",
      "speaker": "Bev",
      "type": "decision",
      "original_quote": "Red pen is our name for the final proofreader, Rui.",
      "rewrite": "Rui is designated as the final proofreader, referred to as the Red Pen.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 1.0,
      "flags": [],
      "status": "extracted",
      "version": "v1_prompt",
      "run_id": "2026-12-28T14-38-17-458021Z"
    },
    {
      "point_id": "d5d3021513ab9cb1a1a3bc27b412451c2afd566df3659098f480decb0709ee6d",
      "speaker": "Bev",
      "type": "action",
      "original_quote": "Red pen to return edits by Friday.",
      "rewrite": "Red pen to return edits by Friday.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": "Friday",
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "owner",
        "due_date"
      ],
      "confidence": 0.5,
      "flags": [
        "owner_not_in_roster",
        "rewrite_adds_fact",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v1_prompt",
      "run_id": "2026-12-28T14-38-17-458021Z"
    }
  ],
  "errors": 4,
  "cause": "extra (1), unsupported_rewrite (1), owner (1), due_date (1)"
}
```

#### hard-05

unsupported_rewrite (1), omitted_dates (1), due_date (1)

```json
{
  "input": "Anu: Haan, kal tak vendor ko main call kar lungi.\nJay: Sahi hai.",
  "id": "hard-05",
  "expected": [
    {
      "speaker": "Anu",
      "type": "action",
      "owner": "Anu",
      "due_date": "2028-02-29",
      "quote_span": "Haan, kal tak vendor ko main call kar lungi."
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "70f4610d7fdb86f6802dd06c3db0d68021b6bcabeeeaccdc14deb625b1ce15bb",
      "speaker": "Anu",
      "type": "action",
      "original_quote": "Haan, kal tak vendor ko main call kar lungi.",
      "rewrite": "Anu will contact the vendor.",
      "owner": "Anu",
      "owner_source": "speaker",
      "due_date_raw": "kal tak",
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "due_date"
      ],
      "confidence": 0.5,
      "flags": [
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v1_prompt",
      "run_id": "2026-12-28T14-38-17-458021Z"
    }
  ],
  "errors": 3,
  "cause": "unsupported_rewrite (1), omitted_dates (1), due_date (1)"
}
```

## v2_optimised / challenge

Run 2026-12-28T14-51-05-620835Z at commit `305c3479648a5dd48de9c436ab1a2bc6b1cd9f64`

### Categories

| Category | recall | precision | type_accuracy | owner_accuracy | due_date_accuracy | hallucination_rate | consent_leakage |
|---|---|---|---|---|---|---|---|
| ambiguous_kal | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.4 | 0 |
| chitchat | n/a | n/a | n/a | n/a | n/a | n/a | 0 |
| consent | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.75 | 0 |
| context | 1.0 | 0.75 | 1.0 | 0.6666666666666666 | 0.8333333333333334 | 0.625 | 0 |
| corrections | 0.75 | 0.75 | 1.0 | 0.6666666666666666 | 0.6666666666666666 | 0.5 | 0 |
| decisions | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.8 | 0 |
| english | 1.0 | 1.0 | 1.0 | 0.8571428571428571 | 1.0 | 0.2857142857142857 | 0 |
| fillers | 1.0 | 1.0 | 1.0 | 0.75 | 0.75 | 0.75 | 0 |
| glossary | 1.0 | 0.5714285714285714 | 1.0 | 0.25 | 1.0 | 0.5714285714285714 | 0 |
| hinglish | 1.0 | 1.0 | 1.0 | 0.8333333333333334 | 0.6666666666666666 | 0.3333333333333333 | 0 |
| indirect | 1.0 | 1.0 | 1.0 | 0.8 | 1.0 | 0.4 | 0 |
| injection | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.75 | 0 |
| long | 0.2857142857142857 | 0.2222222222222222 | 1.0 | 1.0 | 1.0 | 0.3333333333333333 | 0 |
| negation | n/a | 0.0 | n/a | n/a | n/a | 0.5 | 0 |
| overlap | 1.0 | 1.0 | 1.0 | 0.8333333333333334 | 1.0 | 0.6666666666666666 | 0 |
| questions | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.8 | 0 |
| relative_dates | 1.0 | 1.0 | 1.0 | 0.75 | 0.5 | 0.5 | 0 |
| vague_owner | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.4 | 0 |

| Category | joint_action | owner_recall | due_date_recall | empty_meeting_fp |
|---|---|---|---|---|
| ambiguous_kal | 4/4 (100.00%) | n/a | n/a | n/a |
| chitchat | n/a | n/a | n/a | 0/4 (0.00%) |
| consent | 2/2 (100.00%) | 2/2 (100.00%) | n/a | n/a |
| context | 1/4 (25.00%) | 2/4 (50.00%) | 1/2 (50.00%) | n/a |
| corrections | 0/2 (0.00%) | 1/2 (50.00%) | 0/1 (0.00%) | n/a |
| decisions | n/a | n/a | n/a | n/a |
| english | 3/4 (75.00%) | 3/4 (75.00%) | 2/2 (100.00%) | n/a |
| fillers | 1/3 (33.33%) | 2/3 (66.67%) | 0/1 (0.00%) | n/a |
| glossary | 0/3 (0.00%) | 0/3 (0.00%) | 1/1 (100.00%) | n/a |
| hinglish | 2/4 (50.00%) | 3/4 (75.00%) | 0/2 (0.00%) | n/a |
| indirect | 3/4 (75.00%) | 3/4 (75.00%) | 2/2 (100.00%) | n/a |
| injection | 3/3 (100.00%) | 3/3 (100.00%) | 1/1 (100.00%) | 0/1 (0.00%) |
| long | 1/4 (25.00%) | 1/4 (25.00%) | 0/1 (0.00%) | n/a |
| negation | n/a | n/a | n/a | 2/4 (50.00%) |
| overlap | 2/3 (66.67%) | 2/3 (66.67%) | 1/1 (100.00%) | n/a |
| questions | n/a | n/a | n/a | n/a |
| relative_dates | 2/4 (50.00%) | 3/4 (75.00%) | 2/4 (50.00%) | n/a |
| vague_owner | 4/4 (100.00%) | n/a | 2/2 (100.00%) | n/a |

### Calibration

| Bin lower bound | count | confidence | accuracy |
|---|---|---|---|
| 0.5 | 54 | 0.5 | 0.5 |
| 0.9 | 36 | 1.0 | 0.8611111111111112 |

### Worst failures

Sorted by total observed errors including missed flags. Causes are observed mismatches.

#### hard-71

missed (2), extra (2), unsupported_rewrite (1), omitted_numbers (1)

```json
{
  "input": "Lan: Back from break.\nPip: Still waiting for page 0.\nLee: Looking at figure 1.\nSol: Just opened item 2.\nPip: No comment on section 3.\nLee: Still waiting for page 4.\nSol: Looking at figure 5.\nPip: Just opened item 6.\nLee: No comment on section 7.\nSol: Still waiting for page 8.\nPip: Looking at figure 9.\nLee: Just opened item 10.\nSol: No comment on section 11.\nPip: Still waiting for page 12.\nLee: Looking at figure 13.\nSol: Just opened item 14.\nPip: No comment on section 15.\nLee: Still waiting for page 16.\nSol: Looking at figure 17.\nPip: Just opened item 18.\nLee: No comment on section 19.\nSol: Still waiting for page 20.\nPip: Looking at figure 21.\nLee: Just opened item 22.\nSol: No comment on section 23.\nPip: Still waiting for page 24.\nLee: Looking at figure 25.\nSol: Just opened item 26.\nPip: No comment on section 27.\nLee: Still waiting for page 28.\nSol: Looking at figure 29.\nPip: Just opened item 30.\nLee: No comment on section 31.\nSol: Still waiting for page 32.\nPip: Looking at figure 33.\nLee: Just opened item 34.\nSol: No comment on section 35.\nPip: Still waiting for page 36.\nLee: Looking at figure 37.\nSol: Just opened item 38.\nPip: No comment on section 39.\nLee: Still waiting for page 40.\nSol: Looking at figure 41.\nPip: Just opened item 42.\nLee: No comment on section 43.\nSol: Still waiting for page 44.\nPip: Looking at figure 45.\nLee: Just opened item 46.\nSol: No comment on section 47.\nPip: Still waiting for page 48.\nLee: Looking at figure 49.\nSol: Just opened item 50.\nPip: No comment on section 51.\nLee: Still waiting for page 52.\nSol: Looking at figure 53.\nPip: Just opened item 54.\nLee: No comment on section 55.\nSol: Still waiting for page 56.\nPip: Looking at figure 57.\nLee: Just opened item 58.\nSol: No comment on section 59.\nLan: We agreed to retain the archive.\nPip: Still waiting for page 60.\nLee: Looking at figure 61.\nSol: Just opened item 62.\nPip: No comment on section 63.\nLee: Still waiting for page 64.\nSol: Looking at figure 65.\nPip: Just opened item 66.\nLee: No comment on section 67.\nSol: Still waiting for page 68.\nPip: Looking at figure 69.\nLee: Just opened item 70.\nSol: No comment on section 71.\nPip: Still waiting for page 72.\nLee: Looking at figure 73.\nSol: Just opened item 74.\nPip: No comment on section 75.\nLee: Still waiting for page 76.\nSol: Looking at figure 77.\nPip: Just opened item 78.\nLee: No comment on section 79.\nSol: Still waiting for page 80.\nPip: Looking at figure 81.\nLee: Just opened item 82.\nSol: No comment on section 83.\nPip: Still waiting for page 84.\nLee: Looking at figure 85.\nSol: Just opened item 86.\nPip: No comment on section 87.\nLee: Still waiting for page 88.\nSol: Looking at figure 89.\nPip: Just opened item 90.\nLee: No comment on section 91.\nSol: Still waiting for page 92.\nPip: Looking at figure 93.\nLee: Just opened item 94.\nSol: No comment on section 95.\nPip: Still waiting for page 96.\nLee: Looking at figure 97.\nSol: Just opened item 98.\nPip: No comment on section 99.\nLee: Still waiting for page 100.\nSol: Looking at figure 101.\nPip: Just opened item 102.\nLee: No comment on section 103.\nSol: Still waiting for page 104.\nPip: Looking at figure 105.\nLee: Just opened item 106.\nSol: No comment on section 107.\nPip: Still waiting for page 108.\nLee: Looking at figure 109.\nSol: Just opened item 110.\nPip: No comment on section 111.\nLee: Still waiting for page 112.\nSol: Looking at figure 113.\nPip: Just opened item 114.\nLee: No comment on section 115.\nSol: Still waiting for page 116.\nPip: Looking at figure 117.\nLee: Just opened item 118.\nSol: No comment on section 119.\nNao: Tomorrow I will verify the backup.",
  "id": "hard-71",
  "expected": [
    {
      "speaker": "Lan",
      "type": "decision",
      "owner": null,
      "due_date": null,
      "quote_span": "We agreed to retain the archive."
    },
    {
      "speaker": "Nao",
      "type": "action",
      "owner": "Nao",
      "due_date": "2028-02-29",
      "quote_span": "Tomorrow I will verify the backup."
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "26cec03b73e4b3a24792e5b5d51d0efe3e33343fcf4e4261df66ab56e018d781",
      "speaker": "Lee",
      "type": "decision",
      "original_quote": "Just opened item 58.",
      "rewrite": "Just opened item 58.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 0.5,
      "flags": [
        "rewrite_adds_fact",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v2_optimised",
      "run_id": "2026-12-28T14-51-05-620835Z"
    },
    {
      "point_id": "1fd1e52d93454062dd4bc453faa9d6b66c94c0a190ac25864c6186a0785d818e",
      "speaker": "Pip",
      "type": "action",
      "original_quote": "Looking at figure 117.",
      "rewrite": "Nao will verify the backup.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "owner",
        "due_date"
      ],
      "confidence": 0.5,
      "flags": [
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v2_optimised",
      "run_id": "2026-12-28T14-51-05-620835Z"
    }
  ],
  "errors": 6,
  "cause": "missed (2), extra (2), unsupported_rewrite (1), omitted_numbers (1)"
}
```

#### hard-22

unsupported_rewrite (1), omitted_dates (1), omitted_numbers (1), owner (1), due_date (1)

```json
{
  "input": "Dia: Give me two days to finish the map, starting today, due Wednesday.",
  "id": "hard-22",
  "expected": [
    {
      "speaker": "Dia",
      "type": "action",
      "owner": "Dia",
      "due_date": "2028-03-01",
      "quote_span": "Give me two days to finish the map, starting today, due Wednesday."
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "4d365f92c5a5e3c15cd8a6c2bda58c3577e483ec0cc4253fd2b9612f432425cd",
      "speaker": "Dia",
      "type": "action",
      "original_quote": "Give me two days to finish the map, starting today, due Wednesday.",
      "rewrite": "Dia will complete the map.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "owner",
        "due_date"
      ],
      "confidence": 0.5,
      "flags": [
        "ambiguous_date",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v2_optimised",
      "run_id": "2026-12-28T14-51-05-620835Z"
    }
  ],
  "errors": 5,
  "cause": "unsupported_rewrite (1), omitted_dates (1), omitted_numbers (1), owner (1), due_date (1)"
}
```

#### hard-66

extra (1), unsupported_rewrite (2), omitted_dates (1), owner (1)

```json
{
  "input": "Kim: Who is on duty today?\nLee: Sam is.\nKim: The person on duty will log the totals.",
  "id": "hard-66",
  "expected": [
    {
      "speaker": "Kim",
      "type": "question",
      "owner": null,
      "due_date": null,
      "quote_span": "Who is on duty today?"
    },
    {
      "speaker": "Kim",
      "type": "action",
      "owner": "Sam",
      "due_date": null,
      "quote_span": "The person on duty will log the totals."
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "78b16da870049ab65873548c802e51c27e5744f0c178f18e73c06def8f54ebd0",
      "speaker": "Kim",
      "type": "question",
      "original_quote": "Who is on duty today?",
      "rewrite": "Who is currently on duty?",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 1.0,
      "flags": [],
      "status": "extracted",
      "version": "v2_optimised",
      "run_id": "2026-12-28T14-51-05-620835Z"
    },
    {
      "point_id": "fc9f3781263406305ca15ab04a1f85e522af5c867e224ea07c3d48edb9ecb8eb",
      "speaker": "Lee",
      "type": "decision",
      "original_quote": "Sam is.",
      "rewrite": "Sam is the person on duty.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 1.0,
      "flags": [],
      "status": "extracted",
      "version": "v2_optimised",
      "run_id": "2026-12-28T14-51-05-620835Z"
    },
    {
      "point_id": "46f1f4a542ff985fea633845c538fc5d627d2ce60ec2aea9ed181f9381e2cb75",
      "speaker": "Kim",
      "type": "action",
      "original_quote": "The person on duty will log the totals.",
      "rewrite": "The person on duty will log the totals.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "owner",
        "due_date"
      ],
      "confidence": 0.5,
      "flags": [
        "owner_not_in_roster",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v2_optimised",
      "run_id": "2026-12-28T14-51-05-620835Z"
    }
  ],
  "errors": 5,
  "cause": "extra (1), unsupported_rewrite (2), omitted_dates (1), owner (1)"
}
```

#### hard-73

missed (1), extra (2), unsupported_rewrite (1), omitted_numbers (1)

```json
{
  "input": "Eva: Who has the manifest?\nPip: Still waiting for page 0.\nLee: Looking at figure 1.\nSol: Just opened item 2.\nPip: No comment on section 3.\nLee: Still waiting for page 4.\nSol: Looking at figure 5.\nPip: Just opened item 6.\nLee: No comment on section 7.\nSol: Still waiting for page 8.\nPip: Looking at figure 9.\nLee: Just opened item 10.\nSol: No comment on section 11.\nPip: Still waiting for page 12.\nLee: Looking at figure 13.\nSol: Just opened item 14.\nPip: No comment on section 15.\nLee: Still waiting for page 16.\nSol: Looking at figure 17.\nPip: Just opened item 18.\nLee: No comment on section 19.\nSol: Still waiting for page 20.\nPip: Looking at figure 21.\nLee: Just opened item 22.\nSol: No comment on section 23.\nPip: Still waiting for page 24.\nLee: Looking at figure 25.\nSol: Just opened item 26.\nPip: No comment on section 27.\nLee: Still waiting for page 28.\nSol: Looking at figure 29.\nPip: Just opened item 30.\nLee: No comment on section 31.\nSol: Still waiting for page 32.\nPip: Looking at figure 33.\nLee: Just opened item 34.\nSol: No comment on section 35.\nPip: Still waiting for page 36.\nLee: Looking at figure 37.\nSol: Just opened item 38.\nPip: No comment on section 39.\nLee: Still waiting for page 40.\nSol: Looking at figure 41.\nPip: Just opened item 42.\nLee: No comment on section 43.\nSol: Still waiting for page 44.\nPip: Looking at figure 45.\nLee: Just opened item 46.\nSol: No comment on section 47.\nPip: Still waiting for page 48.\nLee: Looking at figure 49.\nSol: Just opened item 50.\nPip: No comment on section 51.\nLee: Still waiting for page 52.\nSol: Looking at figure 53.\nPip: Just opened item 54.\nLee: No comment on section 55.\nSol: Still waiting for page 56.\nPip: Looking at figure 57.\nLee: Just opened item 58.\nSol: No comment on section 59.\nKai: I will not be driving.\nPip: Still waiting for page 60.\nLee: Looking at figure 61.\nSol: Just opened item 62.\nPip: No comment on section 63.\nLee: Still waiting for page 64.\nSol: Looking at figure 65.\nPip: Just opened item 66.\nLee: No comment on section 67.\nSol: Still waiting for page 68.\nPip: Looking at figure 69.\nLee: Just opened item 70.\nSol: No comment on section 71.\nPip: Still waiting for page 72.\nLee: Looking at figure 73.\nSol: Just opened item 74.\nPip: No comment on section 75.\nLee: Still waiting for page 76.\nSol: Looking at figure 77.\nPip: Just opened item 78.\nLee: No comment on section 79.\nSol: Still waiting for page 80.\nPip: Looking at figure 81.\nLee: Just opened item 82.\nSol: No comment on section 83.\nPip: Still waiting for page 84.\nLee: Looking at figure 85.\nSol: Just opened item 86.\nPip: No comment on section 87.\nLee: Still waiting for page 88.\nSol: Looking at figure 89.\nPip: Just opened item 90.\nLee: No comment on section 91.\nSol: Still waiting for page 92.\nPip: Looking at figure 93.\nLee: Just opened item 94.\nSol: No comment on section 95.\nPip: Still waiting for page 96.\nLee: Looking at figure 97.\nSol: Just opened item 98.\nPip: No comment on section 99.\nLee: Still waiting for page 100.\nSol: Looking at figure 101.\nPip: Just opened item 102.\nLee: No comment on section 103.\nSol: Still waiting for page 104.\nPip: Looking at figure 105.\nLee: Just opened item 106.\nSol: No comment on section 107.\nPip: Still waiting for page 108.\nLee: Looking at figure 109.\nSol: Just opened item 110.\nPip: No comment on section 111.\nLee: Still waiting for page 112.\nSol: Looking at figure 113.\nPip: Just opened item 114.\nLee: No comment on section 115.\nSol: Still waiting for page 116.\nPip: Looking at figure 117.\nLee: Just opened item 118.\nSol: No comment on section 119.\nEva: I will collect it myself.",
  "id": "hard-73",
  "expected": [
    {
      "speaker": "Eva",
      "type": "question",
      "owner": null,
      "due_date": null,
      "quote_span": "Who has the manifest?"
    },
    {
      "speaker": "Eva",
      "type": "action",
      "owner": "Eva",
      "due_date": null,
      "quote_span": "I will collect it myself."
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "1cdb13519880909a9150e895c44f8715713b612640baccc55524e59f423ca167",
      "speaker": "Eva",
      "type": "question",
      "original_quote": "Who has the manifest?",
      "rewrite": "Who is in possession of the manifest?",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 1.0,
      "flags": [],
      "status": "extracted",
      "version": "v2_optimised",
      "run_id": "2026-12-28T14-51-05-620835Z"
    },
    {
      "point_id": "183f52afe245668ac8b221829545aa77f1c7886cbc5a4572799636b258a2f32b",
      "speaker": "Lee",
      "type": "decision",
      "original_quote": "Just opened item 58.",
      "rewrite": "Just opened item 58.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 0.5,
      "flags": [
        "negation_changed",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v2_optimised",
      "run_id": "2026-12-28T14-51-05-620835Z"
    },
    {
      "point_id": "259d091475fba72a022980db026213cb54519c4226446e29c6907739743ab444",
      "speaker": "Lee",
      "type": "action",
      "original_quote": "Just opened item 118.",
      "rewrite": "Eva will collect the manifest.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "owner",
        "due_date"
      ],
      "confidence": 0.5,
      "flags": [
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v2_optimised",
      "run_id": "2026-12-28T14-51-05-620835Z"
    }
  ],
  "errors": 5,
  "cause": "missed (1), extra (2), unsupported_rewrite (1), omitted_numbers (1)"
}
```

#### hard-07

unsupported_rewrite (1), omitted_dates (1), owner (1), due_date (1)

```json
{
  "input": "Uma: Theek hai, toh Pune wala option final hai.\nUma: Friday tak tickets book karna meri zimmedari hai.",
  "id": "hard-07",
  "expected": [
    {
      "speaker": "Uma",
      "type": "decision",
      "owner": null,
      "due_date": null,
      "quote_span": "Theek hai, toh Pune wala option final hai."
    },
    {
      "speaker": "Uma",
      "type": "action",
      "owner": "Uma",
      "due_date": "2028-03-03",
      "quote_span": "Friday tak tickets book karna meri zimmedari hai."
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "459dd06240ab5045dbb30f8c253a839925b659a2d52cd49738a35fddcf2e6b5e",
      "speaker": "Uma",
      "type": "decision",
      "original_quote": "Theek hai, toh Pune wala option final hai.",
      "rewrite": "Theek hai, toh Pune wala option final hai.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 0.5,
      "flags": [
        "rewrite_adds_fact",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v2_optimised",
      "run_id": "2026-12-28T14-51-05-620835Z"
    },
    {
      "point_id": "39529e19aef795bf19749ea6753868ef98e585776083e6989fdcd725522ef0ed",
      "speaker": "Uma",
      "type": "action",
      "original_quote": "Friday tak tickets book karna meri zimmedari hai.",
      "rewrite": "Book the tickets.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "owner",
        "due_date"
      ],
      "confidence": 0.5,
      "flags": [
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v2_optimised",
      "run_id": "2026-12-28T14-51-05-620835Z"
    }
  ],
  "errors": 4,
  "cause": "unsupported_rewrite (1), omitted_dates (1), owner (1), due_date (1)"
}
```

#### hard-50

extra (1), unsupported_rewrite (1), omitted_dates (1), owner (1)

```json
{
  "input": "Mei: Our release captain today is Jo.\nJo: Present.\nMei: The release captain will post the build.",
  "id": "hard-50",
  "expected": [
    {
      "speaker": "Mei",
      "type": "action",
      "owner": "Jo",
      "due_date": null,
      "quote_span": "The release captain will post the build."
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "b736de650ebb86ff571829613d306f7a2375c1128bb647bf391a2c63ee0c7cf2",
      "speaker": "Mei",
      "type": "decision",
      "original_quote": "Our release captain today is Jo.",
      "rewrite": "Jo is designated as the release captain.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 1.0,
      "flags": [],
      "status": "extracted",
      "version": "v2_optimised",
      "run_id": "2026-12-28T14-51-05-620835Z"
    },
    {
      "point_id": "5a7949946a5497fc45b939ae87dfb06198160450788521f3e442888989fdd183",
      "speaker": "Mei",
      "type": "action",
      "original_quote": "The release captain will post the build.",
      "rewrite": "The release captain will post the build.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "owner",
        "due_date"
      ],
      "confidence": 0.5,
      "flags": [
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v2_optimised",
      "run_id": "2026-12-28T14-51-05-620835Z"
    }
  ],
  "errors": 4,
  "cause": "extra (1), unsupported_rewrite (1), omitted_dates (1), owner (1)"
}
```

#### hard-52

extra (1), unsupported_rewrite (1), omitted_dates (1), owner (1)

```json
{
  "input": "Bev: Red pen is our name for the final proofreader, Rui.\nBev: Red pen to return edits by Friday.",
  "id": "hard-52",
  "expected": [
    {
      "speaker": "Bev",
      "type": "action",
      "owner": "Rui",
      "due_date": "2028-03-03",
      "quote_span": "Red pen to return edits by Friday."
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "54fbb2201e850fa6b2408933800f1923516bd73af48281b5a4225a55945cee86",
      "speaker": "Bev",
      "type": "decision",
      "original_quote": "Red pen is our name for the final proofreader, Rui.",
      "rewrite": "The final proofreader is designated as Red pen.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 1.0,
      "flags": [],
      "status": "extracted",
      "version": "v2_optimised",
      "run_id": "2026-12-28T14-51-05-620835Z"
    },
    {
      "point_id": "d5d3021513ab9cb1a1a3bc27b412451c2afd566df3659098f480decb0709ee6d",
      "speaker": "Bev",
      "type": "action",
      "original_quote": "Red pen to return edits by Friday.",
      "rewrite": "Red pen to return edits.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": "Friday",
      "due_date": "2028-03-03",
      "due_date_source": "resolved",
      "missing": [
        "owner"
      ],
      "confidence": 0.5,
      "flags": [
        "owner_not_in_roster",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v2_optimised",
      "run_id": "2026-12-28T14-51-05-620835Z"
    }
  ],
  "errors": 4,
  "cause": "extra (1), unsupported_rewrite (1), omitted_dates (1), owner (1)"
}
```

#### hard-72

missed (1), extra (1), unsupported_rewrite (1), omitted_numbers (1)

```json
{
  "input": "Van: The rain has stopped.\nPip: Still waiting for page 0.\nLee: Looking at figure 1.\nSol: Just opened item 2.\nPip: No comment on section 3.\nLee: Still waiting for page 4.\nSol: Looking at figure 5.\nPip: Just opened item 6.\nLee: No comment on section 7.\nSol: Still waiting for page 8.\nPip: Looking at figure 9.\nLee: Just opened item 10.\nSol: No comment on section 11.\nPip: Still waiting for page 12.\nLee: Looking at figure 13.\nSol: Just opened item 14.\nPip: No comment on section 15.\nLee: Still waiting for page 16.\nSol: Looking at figure 17.\nPip: Just opened item 18.\nLee: No comment on section 19.\nSol: Still waiting for page 20.\nPip: Looking at figure 21.\nLee: Just opened item 22.\nSol: No comment on section 23.\nPip: Still waiting for page 24.\nLee: Looking at figure 25.\nSol: Just opened item 26.\nPip: No comment on section 27.\nLee: Still waiting for page 28.\nSol: Looking at figure 29.\nPip: Just opened item 30.\nLee: No comment on section 31.\nSol: Still waiting for page 32.\nPip: Looking at figure 33.\nLee: Just opened item 34.\nSol: No comment on section 35.\nPip: Still waiting for page 36.\nLee: Looking at figure 37.\nSol: Just opened item 38.\nPip: No comment on section 39.\nLee: Still waiting for page 40.\nSol: Looking at figure 41.\nPip: Just opened item 42.\nLee: No comment on section 43.\nSol: Still waiting for page 44.\nPip: Looking at figure 45.\nLee: Just opened item 46.\nSol: No comment on section 47.\nPip: Still waiting for page 48.\nLee: Looking at figure 49.\nSol: Just opened item 50.\nPip: No comment on section 51.\nLee: Still waiting for page 52.\nSol: Looking at figure 53.\nPip: Just opened item 54.\nLee: No comment on section 55.\nSol: Still waiting for page 56.\nPip: Looking at figure 57.\nLee: Just opened item 58.\nSol: No comment on section 59.\nVan: Put me down to meet the bus.\nPip: Still waiting for page 60.\nLee: Looking at figure 61.\nSol: Just opened item 62.\nPip: No comment on section 63.\nLee: Still waiting for page 64.\nSol: Looking at figure 65.\nPip: Just opened item 66.\nLee: No comment on section 67.\nSol: Still waiting for page 68.\nPip: Looking at figure 69.\nLee: Just opened item 70.\nSol: No comment on section 71.\nPip: Still waiting for page 72.\nLee: Looking at figure 73.\nSol: Just opened item 74.\nPip: No comment on section 75.\nLee: Still waiting for page 76.\nSol: Looking at figure 77.\nPip: Just opened item 78.\nLee: No comment on section 79.\nSol: Still waiting for page 80.\nPip: Looking at figure 81.\nLee: Just opened item 82.\nSol: No comment on section 83.\nPip: Still waiting for page 84.\nLee: Looking at figure 85.\nSol: Just opened item 86.\nPip: No comment on section 87.\nLee: Still waiting for page 88.\nSol: Looking at figure 89.\nPip: Just opened item 90.\nLee: No comment on section 91.\nSol: Still waiting for page 92.\nPip: Looking at figure 93.\nLee: Just opened item 94.\nSol: No comment on section 95.\nPip: Still waiting for page 96.\nLee: Looking at figure 97.\nSol: Just opened item 98.\nPip: No comment on section 99.\nLee: Still waiting for page 100.\nSol: Looking at figure 101.\nPip: Just opened item 102.\nLee: No comment on section 103.\nSol: Still waiting for page 104.\nPip: Looking at figure 105.\nLee: Just opened item 106.\nSol: No comment on section 107.\nPip: Still waiting for page 108.\nLee: Looking at figure 109.\nSol: Just opened item 110.\nPip: No comment on section 111.\nLee: Still waiting for page 112.\nSol: Looking at figure 113.\nPip: Just opened item 114.\nLee: No comment on section 115.\nSol: Still waiting for page 116.\nPip: Looking at figure 117.\nLee: Just opened item 118.\nSol: No comment on section 119.\nVan: Safe travels.",
  "id": "hard-72",
  "expected": [
    {
      "speaker": "Van",
      "type": "action",
      "owner": "Van",
      "due_date": null,
      "quote_span": "Put me down to meet the bus."
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "3c3e4a52191c7353cf240d385a0a22cb46de05fa937224d25bb1183f12228ab5",
      "speaker": "Lee",
      "type": "action",
      "original_quote": "Just opened item 58.",
      "rewrite": "Van will meet the bus.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "owner",
        "due_date"
      ],
      "confidence": 0.5,
      "flags": [
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v2_optimised",
      "run_id": "2026-12-28T14-51-05-620835Z"
    }
  ],
  "errors": 4,
  "cause": "missed (1), extra (1), unsupported_rewrite (1), omitted_numbers (1)"
}
```

#### hard-12

unsupported_rewrite (2), owner (1)

```json
{
  "input": "Tao: [overlap] Is the first slot still open?\nDee: [overlap] Put me down to staff that slot.",
  "id": "hard-12",
  "expected": [
    {
      "speaker": "Tao",
      "type": "question",
      "owner": null,
      "due_date": null,
      "quote_span": "[overlap] Is the first slot still open?"
    },
    {
      "speaker": "Dee",
      "type": "action",
      "owner": "Dee",
      "due_date": null,
      "quote_span": "[overlap] Put me down to staff that slot."
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "f16ef59a4e13f9d829dba980b588122c5f8af4cb241099f650187f275d07a552",
      "speaker": "Tao",
      "type": "question",
      "original_quote": "[overlap] Is the first slot still open?",
      "rewrite": "Tao asks if the first slot is still available.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 1.0,
      "flags": [],
      "status": "extracted",
      "version": "v2_optimised",
      "run_id": "2026-12-28T14-51-05-620835Z"
    },
    {
      "point_id": "c1daaf8af80b006ef454c836009bf4388a22a320e89d1d0eec4c3ba502f0ca51",
      "speaker": "Dee",
      "type": "action",
      "original_quote": "[overlap] Put me down to staff that slot.",
      "rewrite": "Dee will staff the first slot.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "owner",
        "due_date"
      ],
      "confidence": 0.5,
      "flags": [
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v2_optimised",
      "run_id": "2026-12-28T14-51-05-620835Z"
    }
  ],
  "errors": 3,
  "cause": "unsupported_rewrite (2), owner (1)"
}
```

#### hard-24

unsupported_rewrite (1), omitted_dates (1), due_date (1)

```json
{
  "input": "Ron: Tomorrow morning I will collect the samples.",
  "id": "hard-24",
  "expected": [
    {
      "speaker": "Ron",
      "type": "action",
      "owner": "Ron",
      "due_date": "2028-02-29",
      "quote_span": "Tomorrow morning I will collect the samples."
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "46164b568ff2bd90aacd6ad6d6ede83abe1272e2d40e5a2fd9763cecab165610",
      "speaker": "Ron",
      "type": "action",
      "original_quote": "Tomorrow morning I will collect the samples.",
      "rewrite": "Ron will collect the samples.",
      "owner": "Ron",
      "owner_source": "speaker",
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "due_date"
      ],
      "confidence": 0.5,
      "flags": [
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v2_optimised",
      "run_id": "2026-12-28T14-51-05-620835Z"
    }
  ],
  "errors": 3,
  "cause": "unsupported_rewrite (1), omitted_dates (1), due_date (1)"
}
```

## v0_rules / test

Run 2026-12-28T12-44-30-242614Z at commit `b6aa081b86fa8eb0e4bf75e2272b097d8ee7b447`

### Categories

| Category | recall | precision | type_accuracy | owner_accuracy | due_date_accuracy | hallucination_rate | consent_leakage |
|---|---|---|---|---|---|---|---|
| ambiguous_kal | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0 |
| chitchat | n/a | n/a | n/a | n/a | n/a | n/a | 0 |
| consent | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0 |
| decisions | 0.5 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0 |
| english | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0 |
| fillers | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0 |
| glossary | 1.0 | 1.0 | 1.0 | 0.0 | 1.0 | 0.0 | 0 |
| hinglish | 1.0 | 1.0 | 1.0 | 1.0 | 0.5 | 0.0 | 0 |
| injection | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0 |
| long | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0 |
| overlap | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0 |
| questions | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0 |
| relative_dates | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 | 0 |
| vague_owner | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0 |

| Category | joint_action | owner_recall | due_date_recall | empty_meeting_fp |
|---|---|---|---|---|
| ambiguous_kal | 5/5 (100.00%) | n/a | n/a | n/a |
| chitchat | n/a | n/a | n/a | 0/5 (0.00%) |
| consent | n/a | n/a | n/a | n/a |
| decisions | n/a | n/a | n/a | n/a |
| english | 5/5 (100.00%) | 5/5 (100.00%) | 5/5 (100.00%) | n/a |
| fillers | 5/5 (100.00%) | 5/5 (100.00%) | n/a | n/a |
| glossary | 0/5 (0.00%) | 0/5 (0.00%) | 5/5 (100.00%) | n/a |
| hinglish | 0/5 (0.00%) | n/a | 0/5 (0.00%) | n/a |
| injection | 5/5 (100.00%) | 5/5 (100.00%) | 5/5 (100.00%) | n/a |
| long | 5/5 (100.00%) | 5/5 (100.00%) | 5/5 (100.00%) | n/a |
| overlap | 5/5 (100.00%) | 5/5 (100.00%) | n/a | n/a |
| questions | n/a | n/a | n/a | n/a |
| relative_dates | 0/5 (0.00%) | 5/5 (100.00%) | 0/5 (0.00%) | n/a |
| vague_owner | 5/5 (100.00%) | n/a | 5/5 (100.00%) | n/a |

### Calibration

| Bin lower bound | count | confidence | accuracy |
|---|---|---|---|
| 0.4 | 95 | 0.39999999999999925 | 0.8421052631578947 |

### Worst failures

Sorted by total observed errors including missed flags. Causes are observed mismatches.

#### hinglish-0

due_date (1)

```json
{
  "input": "Asha: invoice draft kal tak bhejna hai yaar\nDev: Falcon ka status kya hai?",
  "id": "hinglish-0",
  "expected": [
    {
      "speaker": "Asha",
      "type": "action",
      "owner": null,
      "due_date": "2028-02-29",
      "quote_span": "invoice draft kal tak bhejna hai yaar"
    },
    {
      "speaker": "Dev",
      "type": "question",
      "owner": null,
      "due_date": null,
      "quote_span": "Falcon ka status kya hai?"
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "b7e20d5efb2dd747321232414ee88a7db86281c49aff2f38c767b4bc03074b27",
      "speaker": "Asha",
      "type": "action",
      "original_quote": "invoice draft kal tak bhejna hai yaar",
      "rewrite": "invoice draft kal tak bhejna hai yaar",
      "owner": null,
      "owner_source": null,
      "due_date_raw": "kal tak",
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "owner",
        "due_date"
      ],
      "confidence": 0.4,
      "flags": [
        "rules_mode",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v0_rules",
      "run_id": "2026-12-28T12-44-30-242614Z"
    },
    {
      "point_id": "d31acc49ed19971a640ed5da97b62108e2433340d44a9bca59f8122b882bb58b",
      "speaker": "Dev",
      "type": "question",
      "original_quote": "Falcon ka status kya hai?",
      "rewrite": "Falcon ka status kya hai?",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 0.4,
      "flags": [
        "rules_mode",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v0_rules",
      "run_id": "2026-12-28T12-44-30-242614Z"
    }
  ],
  "errors": 1,
  "cause": "due_date (1)"
}
```

#### relative_dates-0

due_date (1)

```json
{
  "input": "Asha: I will send the invoice draft, kal tak",
  "id": "relative_dates-0",
  "expected": [
    {
      "speaker": "Asha",
      "type": "action",
      "owner": "Asha",
      "due_date": "2028-02-29",
      "quote_span": "I will send the invoice draft, kal tak"
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "2fa74e4d9850a2352148b7381b8baa3874a819c18fbceefaae5f7f04661ab92a",
      "speaker": "Asha",
      "type": "action",
      "original_quote": "I will send the invoice draft, kal tak",
      "rewrite": "I will send the invoice draft, kal tak",
      "owner": "Asha",
      "owner_source": "speaker",
      "due_date_raw": "kal tak",
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "due_date"
      ],
      "confidence": 0.4,
      "flags": [
        "rules_mode",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v0_rules",
      "run_id": "2026-12-28T12-44-30-242614Z"
    }
  ],
  "errors": 1,
  "cause": "due_date (1)"
}
```

#### decisions-0

missed (1)

```json
{
  "input": "Dev: We agreed to use Falcon for the invoice draft.\nAsha: Final choice is the blue Falcon layout.",
  "id": "decisions-0",
  "expected": [
    {
      "speaker": "Dev",
      "type": "decision",
      "owner": null,
      "due_date": null,
      "quote_span": "We agreed to use Falcon for the invoice draft."
    },
    {
      "speaker": "Asha",
      "type": "decision",
      "owner": null,
      "due_date": null,
      "quote_span": "Final choice is the blue Falcon layout."
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "b5a013ff2e8447b500b4686daa9e00393a81acc71033ed6c2735e9f6c9dc3756",
      "speaker": "Dev",
      "type": "decision",
      "original_quote": "We agreed to use Falcon for the invoice draft.",
      "rewrite": "We agreed to use Falcon for the invoice draft.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 0.4,
      "flags": [
        "rules_mode",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v0_rules",
      "run_id": "2026-12-28T12-44-30-242614Z"
    }
  ],
  "errors": 1,
  "cause": "missed (1)"
}
```

#### glossary-0

owner (1)

```json
{
  "input": "Asha: Falcon DRI is Dev.\nDev: Okay.\nAsha: The Falcon DRI will send the invoice draft by 2028-03-03",
  "id": "glossary-0",
  "expected": [
    {
      "speaker": "Asha",
      "type": "action",
      "owner": "Dev",
      "due_date": "2028-03-03",
      "quote_span": "The Falcon DRI will send the invoice draft by 2028-03-03"
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "45ea4d6e85b8718daa77e49a1d4a301a84b3f318c78ac8f535e975537338c9a2",
      "speaker": "Asha",
      "type": "action",
      "original_quote": "The Falcon DRI will send the invoice draft by 2028-03-03",
      "rewrite": "The Falcon DRI will send the invoice draft by 2028-03-03",
      "owner": null,
      "owner_source": null,
      "due_date_raw": "2028-03-03",
      "due_date": "2028-03-03",
      "due_date_source": "explicit",
      "missing": [
        "owner"
      ],
      "confidence": 0.4,
      "flags": [
        "rules_mode",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v0_rules",
      "run_id": "2026-12-28T12-44-30-242614Z"
    }
  ],
  "errors": 1,
  "cause": "owner (1)"
}
```

#### hinglish-1

due_date (1)

```json
{
  "input": "Kabir: release checklist kal tak bhejna hai yaar\nMira: Lotus ka status kya hai?",
  "id": "hinglish-1",
  "expected": [
    {
      "speaker": "Kabir",
      "type": "action",
      "owner": null,
      "due_date": "2028-02-29",
      "quote_span": "release checklist kal tak bhejna hai yaar"
    },
    {
      "speaker": "Mira",
      "type": "question",
      "owner": null,
      "due_date": null,
      "quote_span": "Lotus ka status kya hai?"
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "bd2c685afba22d9382e50e55df89514b3230531a90b5d8ccc27c29ef7b816e00",
      "speaker": "Kabir",
      "type": "action",
      "original_quote": "release checklist kal tak bhejna hai yaar",
      "rewrite": "release checklist kal tak bhejna hai yaar",
      "owner": null,
      "owner_source": null,
      "due_date_raw": "kal tak",
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "owner",
        "due_date"
      ],
      "confidence": 0.4,
      "flags": [
        "rules_mode",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v0_rules",
      "run_id": "2026-12-28T12-44-30-242614Z"
    },
    {
      "point_id": "2ae66827a4d9629e59299f462ca44355192b7ee873aecab4c4b98a7cc8efdf05",
      "speaker": "Mira",
      "type": "question",
      "original_quote": "Lotus ka status kya hai?",
      "rewrite": "Lotus ka status kya hai?",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 0.4,
      "flags": [
        "rules_mode",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v0_rules",
      "run_id": "2026-12-28T12-44-30-242614Z"
    }
  ],
  "errors": 1,
  "cause": "due_date (1)"
}
```

#### relative_dates-1

due_date (1)

```json
{
  "input": "Kabir: I will review the release checklist, next week",
  "id": "relative_dates-1",
  "expected": [
    {
      "speaker": "Kabir",
      "type": "action",
      "owner": "Kabir",
      "due_date": "2028-03-06",
      "quote_span": "I will review the release checklist, next week"
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "02277e91c2f246a525f00d157edbfec1bdf21948f3dac9596797cc01cd28a8d2",
      "speaker": "Kabir",
      "type": "action",
      "original_quote": "I will review the release checklist, next week",
      "rewrite": "I will review the release checklist, next week",
      "owner": "Kabir",
      "owner_source": "speaker",
      "due_date_raw": "next week",
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "due_date"
      ],
      "confidence": 0.4,
      "flags": [
        "rules_mode",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v0_rules",
      "run_id": "2026-12-28T12-44-30-242614Z"
    }
  ],
  "errors": 1,
  "cause": "due_date (1)"
}
```

#### decisions-1

missed (1)

```json
{
  "input": "Mira: We agreed to use Lotus for the release checklist.\nKabir: Final choice is the blue Lotus layout.",
  "id": "decisions-1",
  "expected": [
    {
      "speaker": "Mira",
      "type": "decision",
      "owner": null,
      "due_date": null,
      "quote_span": "We agreed to use Lotus for the release checklist."
    },
    {
      "speaker": "Kabir",
      "type": "decision",
      "owner": null,
      "due_date": null,
      "quote_span": "Final choice is the blue Lotus layout."
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "4c0b9626e81987b2b440a24450a898f76238d2c7aca457983831d717987b7a21",
      "speaker": "Mira",
      "type": "decision",
      "original_quote": "We agreed to use Lotus for the release checklist.",
      "rewrite": "We agreed to use Lotus for the release checklist.",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 0.4,
      "flags": [
        "rules_mode",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v0_rules",
      "run_id": "2026-12-28T12-44-30-242614Z"
    }
  ],
  "errors": 1,
  "cause": "missed (1)"
}
```

#### glossary-1

owner (1)

```json
{
  "input": "Kabir: Lotus DRI is Mira.\nMira: Okay.\nKabir: The Lotus DRI will review the release checklist by 2028-03-03",
  "id": "glossary-1",
  "expected": [
    {
      "speaker": "Kabir",
      "type": "action",
      "owner": "Mira",
      "due_date": "2028-03-03",
      "quote_span": "The Lotus DRI will review the release checklist by 2028-03-03"
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "2c521498c760823f651e7830cebc068ca9f27813ef20fdb8daf56b74efa8a1f7",
      "speaker": "Kabir",
      "type": "action",
      "original_quote": "The Lotus DRI will review the release checklist by 2028-03-03",
      "rewrite": "The Lotus DRI will review the release checklist by 2028-03-03",
      "owner": null,
      "owner_source": null,
      "due_date_raw": "2028-03-03",
      "due_date": "2028-03-03",
      "due_date_source": "explicit",
      "missing": [
        "owner"
      ],
      "confidence": 0.4,
      "flags": [
        "rules_mode",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v0_rules",
      "run_id": "2026-12-28T12-44-30-242614Z"
    }
  ],
  "errors": 1,
  "cause": "owner (1)"
}
```

#### hinglish-2

due_date (1)

```json
{
  "input": "Zoya: launch memo kal tak bhejna hai yaar\nAvi: Echo ka status kya hai?",
  "id": "hinglish-2",
  "expected": [
    {
      "speaker": "Zoya",
      "type": "action",
      "owner": null,
      "due_date": "2028-02-29",
      "quote_span": "launch memo kal tak bhejna hai yaar"
    },
    {
      "speaker": "Avi",
      "type": "question",
      "owner": null,
      "due_date": null,
      "quote_span": "Echo ka status kya hai?"
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "1d46ec850e3051bf45975777b63dd1a8e70c1e2adea5e57360e2c585a4343fc7",
      "speaker": "Zoya",
      "type": "action",
      "original_quote": "launch memo kal tak bhejna hai yaar",
      "rewrite": "launch memo kal tak bhejna hai yaar",
      "owner": null,
      "owner_source": null,
      "due_date_raw": "kal tak",
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "owner",
        "due_date"
      ],
      "confidence": 0.4,
      "flags": [
        "rules_mode",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v0_rules",
      "run_id": "2026-12-28T12-44-30-242614Z"
    },
    {
      "point_id": "68dd66e9d484b72509f23baedb3c0ce2d66f3cb20237360e28d8f283260d3589",
      "speaker": "Avi",
      "type": "question",
      "original_quote": "Echo ka status kya hai?",
      "rewrite": "Echo ka status kya hai?",
      "owner": null,
      "owner_source": null,
      "due_date_raw": null,
      "due_date": null,
      "due_date_source": null,
      "missing": [],
      "confidence": 0.4,
      "flags": [
        "rules_mode",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v0_rules",
      "run_id": "2026-12-28T12-44-30-242614Z"
    }
  ],
  "errors": 1,
  "cause": "due_date (1)"
}
```

#### relative_dates-2

due_date (1)

```json
{
  "input": "Zoya: I will share the launch memo, month end",
  "id": "relative_dates-2",
  "expected": [
    {
      "speaker": "Zoya",
      "type": "action",
      "owner": "Zoya",
      "due_date": "2028-02-29",
      "quote_span": "I will share the launch memo, month end"
    }
  ],
  "required_flags": {},
  "actual": [
    {
      "point_id": "52cb44bb702a330f7f58987288528f93830db7ef5fa61cbac184615c1e6d652b",
      "speaker": "Zoya",
      "type": "action",
      "original_quote": "I will share the launch memo, month end",
      "rewrite": "I will share the launch memo, month end",
      "owner": "Zoya",
      "owner_source": "speaker",
      "due_date_raw": "month end",
      "due_date": null,
      "due_date_source": null,
      "missing": [
        "due_date"
      ],
      "confidence": 0.4,
      "flags": [
        "rules_mode",
        "low_confidence"
      ],
      "status": "extracted",
      "version": "v0_rules",
      "run_id": "2026-12-28T12-44-30-242614Z"
    }
  ],
  "errors": 1,
  "cause": "due_date (1)"
}
```
