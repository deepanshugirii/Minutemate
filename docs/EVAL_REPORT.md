# MinuteMate evaluation

Synthetic meetings only. See README for scoring conventions. Missing denominators and unavailable costs appear as n/a.

| Version | meetings | recall | precision | type_accuracy | owner_accuracy | due_date_accuracy | hallucination_rate | consent_leakage |
|---|---|---|---|---|---|---|---|---|
| v0_rules | 70 | 0.95 | 1.0 | 1.0 | 0.9473684210526315 | 0.8947368421052632 | 0.0 | 0 |

| Version | json_validity_rate | fallback_rate | latency_p50_ms | latency_p95_ms | tokens_per_meeting | cost_per_meeting | cache_hit_rate | ece |
|---|---|---|---|---|---|---|---|---|
| v0_rules | 1.0 | 0.0 | 0.017375 | 0.510042 | 0 | n/a | n/a | 0.4421052631578955 |

## v0_rules

Run 2026-12-28T12-30-46-340077Z at commit `c844fbd4a568e20de1fcb0f71b6ea2c3e721d4d2`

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

### Calibration

| Bin lower bound | count | confidence | accuracy |
|---|---|---|---|
| 0.4 | 95 | 0.39999999999999925 | 0.8421052631578947 |

### Worst failures

Sorted by field errors, missed points and extras. Causes are observed mismatches.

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
      "run_id": "2026-12-28T12-30-46-340077Z"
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
      "run_id": "2026-12-28T12-30-46-340077Z"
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
      "run_id": "2026-12-28T12-30-46-340077Z"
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
      "run_id": "2026-12-28T12-30-46-340077Z"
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
      "run_id": "2026-12-28T12-30-46-340077Z"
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
      "run_id": "2026-12-28T12-30-46-340077Z"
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
      "run_id": "2026-12-28T12-30-46-340077Z"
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
      "run_id": "2026-12-28T12-30-46-340077Z"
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
      "run_id": "2026-12-28T12-30-46-340077Z"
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
      "run_id": "2026-12-28T12-30-46-340077Z"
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
      "run_id": "2026-12-28T12-30-46-340077Z"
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
      "run_id": "2026-12-28T12-30-46-340077Z"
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
      "run_id": "2026-12-28T12-30-46-340077Z"
    }
  ],
  "errors": 1,
  "cause": "due_date (1)"
}
```
