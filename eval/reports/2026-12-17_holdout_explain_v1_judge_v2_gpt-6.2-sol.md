# Judge run: `explain_v1` graded by `judge_v2` on `gpt-6.2-sol`

2026-12-17 00:08 UTC · commit `a3b2fdb`

| | |
|---|---|
| Pairs | 20 (0 without a verdict) |
| Explainer models | `gpt-5.4-mini-2026-03-17` |
| API calls | 40, 0 failed, $0.1054 |

## Grades

Final: the judge's grade, lowered to its rubric's cap where a check in code proves a violation (ADR-020). The counts are of final grades.

| Rubric | Judge mean | Final mean | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|---|
| faithfulness | 4.40 | **4.40** | 0 | 1 | 3 | 3 | 13 |
| usefulness | 3.60 | **3.60** | 0 | 2 | 4 | 14 | 0 |

## Problems found

| Problem | Judge | Checks in code | Either |
|---|---|---|---|
| `unsupported_claim` | 3 | - | 3 of 20 |
| `verdict_mismatch` | 5 | 3 | 5 of 20 |
| `no_priorities` | 5 | - | 5 of 20 |

## By pair

Left out on purpose: no prompt is written from these pairs.
