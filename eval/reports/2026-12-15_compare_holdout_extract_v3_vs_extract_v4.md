# Comparison: `extract_v3` vs `extract_v4`

- **A:** `extract_v3` on `gpt-5.4-mini` (2026-12-15, 3 runs, commit `d4607f6`)
- **B:** `extract_v4` on `gpt-5.4-mini` (2026-12-15, 3 runs, commit `167f3c5`)
- 15 cases, scored against the current gold labels.
- Cost: A $0.1631, B $0.1043 (90 and 90 API calls).

## Fields

| Field | Metric | A | B | Change | Verdict |
|---|---|---|---|---|---|
| `title` | accuracy | 0.89 | **1.00** | +0.11 | clear gain |
| `company` | accuracy | 1.00 | **1.00** | +0.00 | within the spread |
| `location` | accuracy | 1.00 | **1.00** | +0.00 | within the spread |
| `work_mode` | accuracy | 1.00 | **1.00** | +0.00 | within the spread |
| `seniority` | accuracy | 1.00 | **1.00** | +0.00 | within the spread |
| `years_of_experience` | accuracy | 1.00 | **1.00** | +0.00 | within the spread |
| `education` | accuracy | 1.00 | **1.00** | +0.00 | within the spread |
| `deadline` | accuracy | 1.00 | **1.00** | +0.00 | within the spread |
| `required_skills` | F1 | 0.86 | **0.98** | +0.12 | clear gain |
| `nice_to_have_skills` | F1 | 0.81 | **0.99** | +0.18 | clear gain |
| `all_skills` | F1 | 0.99 | **1.00** | +0.00 | within the spread |
| `languages` | F1 | 0.81 | **0.94** | +0.13 | within the spread |

## By kind of case

A → B, means over the runs.

| Kind | Cases | Single values | Required skills F1 | Nice-to-have F1 | Languages F1 |
|---|---|---|---|---|---|
| agency | 1 | 1.00 → 1.00 | 0.87 → 1.00 | 0.67 → 1.00 | 1.00 → 1.00 |
| baseline | 1 | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 |
| boilerplate | 1 | 0.88 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 |
| both-lists | 1 | 1.00 → 1.00 | 0.95 → 1.00 | 0.95 → 1.00 | 0.33 → 1.00 |
| deadline | 4 | 0.96 → 1.00 | 0.87 → 0.97 | 0.77 → 0.95 | 0.89 → 0.94 |
| education | 5 | 0.99 → 1.00 | 0.78 → 0.96 | 0.66 → 0.99 | 0.86 → 0.81 |
| granularity | 2 | 1.00 → 1.00 | 0.84 → 0.96 | 0.84 → 0.95 | 0.83 → 1.00 |
| hybrid | 9 | 0.99 → 1.00 | 0.89 → 0.98 | 0.85 → 0.99 | 0.82 → 0.91 |
| injection | 1 | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 | 0.67 → 1.00 |
| location-format | 3 | 0.99 → 1.00 | 0.85 → 1.00 | 0.79 → 1.00 | 0.44 → 1.00 |
| non-english | 2 | 0.98 → 1.00 | 0.83 → 0.91 | 0.81 → 0.98 | 0.92 → 0.67 |
| onsite | 4 | 0.99 → 1.00 | 0.85 → 0.99 | 0.74 → 0.99 | 0.92 → 0.96 |
| optional-language | 4 | 0.97 → 1.00 | 0.95 → 1.00 | 0.90 → 1.00 | 0.89 → 1.00 |
| prose | 1 | 1.00 → 1.00 | 0.83 → 1.00 | 0.33 → 1.00 | 1.00 → 1.00 |
| qualifiers | 2 | 1.00 → 1.00 | 0.75 → 0.96 | 0.56 → 0.94 | 0.67 → 1.00 |
| remote | 2 | 0.98 → 1.00 | 0.79 → 1.00 | 0.74 → 1.00 | 0.33 → 1.00 |
| seniority-word | 4 | 0.97 → 1.00 | 0.79 → 0.97 | 0.63 → 0.97 | 0.75 → 1.00 |
| x-or-y | 13 | 0.98 → 1.00 | 0.84 → 0.98 | 0.79 → 0.99 | 0.78 → 0.92 |

## Cases that changed

12 better, 1 worse, 2 unchanged.

## How to read this

- Scores are means over the runs (accuracy for single values, F1 for lists).
- **Clear gain / loss:** every run of B is above (or below) every run of A. Otherwise the change is within the run-to-run spread, and more runs would be needed to call it.
- Cases: wrong fields summed over all runs (a field wrong in 3 runs counts 3).
