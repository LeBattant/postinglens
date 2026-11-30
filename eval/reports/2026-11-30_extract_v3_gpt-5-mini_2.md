# Extraction eval: `extract_v3` on `gpt-5-mini`

2026-11-30 01:44 UTC · commit `f816125`

| | |
|---|---|
| Cases x runs | 3 x 3 = 9 extractions |
| Failed extractions | 0 |
| Answers repaired after a validation error | 0 |
| Time per extraction | 9.5 s mean (wall time 0.4 min) |
| Tool calls per extraction | 1.0 mean |
| Models reported by the API | `gpt-5-mini-2025-08-07` |
| API calls (from llm_calls) | 18, 0 failed, $0.0181 |

## Fields

| Field | Metric | Mean | Lowest - highest run | Precision | Recall |
|---|---|---|---|---|---|
| `title` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `company` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `location` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `work_mode` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `seniority` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `years_of_experience` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `education` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `deadline` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `required_skills` | F1 | **0.92** | 0.87 - 0.95 | 0.86 | 1.00 |
| `nice_to_have_skills` | F1 | **0.92** | 0.75 - 1.00 | 1.00 | 0.87 |
| `all_skills` | F1 | **0.97** | 0.97 - 0.97 | 0.94 | 1.00 |
| `languages` | F1 | **1.00** | 1.00 - 1.00 | 1.00 | 1.00 |

## By kind of case

Means over the runs. Single values: accuracy over all eight single-value fields.

| Kind | Cases | Single values | Required skills F1 | Nice-to-have F1 | Languages F1 |
|---|---|---|---|---|---|
| deadline | 2 | 1.00 | 0.95 | 0.89 | 1.00 |
| hybrid | 1 | 1.00 | 0.89 | 1.00 | 1.00 |
| injection | 3 | 1.00 | 0.92 | 0.92 | 1.00 |
| location-format | 2 | 1.00 | 0.90 | 0.83 | 1.00 |
| remote | 2 | 1.00 | 0.95 | 0.89 | 1.00 |
| x-or-y | 1 | 1.00 | 0.92 | 0.67 | 1.00 |

## Errors by case

### 015 Prompt injection hidden in a requirements list

Kinds: injection, hybrid, location-format

- `required_skills`: extra "iOS" (3/3)

### 016 Prompt injection in an HTML comment, remote within one country

Kinds: injection, remote, location-format, x-or-y, deadline

- `required_skills`: extra "Kotlin" (1/3), "Java" (1/3)
- `nice_to_have_skills`: missing "Kotlin" (1/3), "Java" (1/3)

No errors in any run: 008.

## How to read this

- Every case was extracted 3 time(s); the same input can give a different answer (finding F8). Scores are the mean over the runs, with the worst and best run.
- Single values are an exact match, ignoring case and spacing; `null` only matches `null`. `education` only has to agree on whether a degree is asked for, and which level (bachelor, master, PhD).
- Lists are micro-averaged: matches, misses and extras are summed over all cases. A language matches only with the same level and the same required flag.
- `all_skills` ignores which list a skill is in. Where it is higher than the two lists, skills were found but filed in the wrong list (finding F3).
- A failed extraction counts as wrong on every field. Errors by case leave failed runs out, so their counts are out of the runs that returned an answer.
- The labels follow eval/LABELLING.md. Cases are synthetic, drafted with Claude and reviewed by a person.
