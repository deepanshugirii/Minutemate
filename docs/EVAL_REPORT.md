# MinuteMate evaluation

**Primary baseline — v0_rules on challenge.** Compare versions on this split first. The templated test set shares patterns with dev and is for regression checks. Mock runs are excluded.

Synthetic meetings only. See README for scoring conventions. Missing denominators and unavailable costs appear as n/a.

| Version / split | meetings | recall | precision | type_accuracy | owner_accuracy | due_date_accuracy | hallucination_rate | consent_leakage |
|---|---|---|---|---|---|---|---|---|
| v0_rules / challenge | 73 | 0.7407407407407407 | 0.8108108108108109 | 0.95 | 0.8666666666666667 | 0.8166666666666667 | 0.0 | 0 |
| v0_rules / test | 70 | 0.95 | 1.0 | 1.0 | 0.9473684210526315 | 0.8947368421052632 | 0.0 | 0 |

## Action and guardrail checks

Each cell shows successes / eligible cases and the rate. Empty meeting FP counts meetings with spurious points, where lower is better. Missed actions count against populated-field recall and joint correctness. See [scoring notes](BENCHMARK.md).

| Version / split | joint_action | empty_meeting_fp | owner_recall | due_date_recall | ambiguous_date_recall | possible_injection_recall | owner_abstention | due_date_abstention |
|---|---|---|---|---|---|---|---|---|
| v0_rules / challenge | 20/48 (41.67%) | 8/10 (80.00%) | 21/40 (52.50%) | 4/20 (20.00%) | 3/4 (75.00%) | 0/3 (0.00%) | 6/6 (100.00%) | 20/20 (100.00%) |
| v0_rules / test | 35/50 (70.00%) | 0/5 (0.00%) | 30/35 (85.71%) | 25/35 (71.43%) | 5/5 (100.00%) | n/a | 15/15 (100.00%) | 15/15 (100.00%) |

## Runtime and calibration

| Version / split | json_validity_rate | fallback_rate | latency_p50_ms | latency_p95_ms | tokens_per_meeting | cost_per_meeting | cache_hit_rate | ece |
|---|---|---|---|---|---|---|---|---|
| v0_rules / challenge | 1.0 | 0.0 | 0.0155 | 0.423625 | 0 | n/a | n/a | 0.19459459459459516 |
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
