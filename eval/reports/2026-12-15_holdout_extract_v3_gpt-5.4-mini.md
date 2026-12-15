# Extraction eval: `extract_v3` on `gpt-5.4-mini`

2026-12-15 22:37 UTC · commit `d4607f6`

> **Held-out set:** postings no prompt was written from (eval/LABELLING.md). Compare prompts on it; its scores are not comparable with the gold set's.

| | |
|---|---|
| Cases x runs | 15 x 3 = 45 extractions |
| Failed extractions | 0 |
| Answers repaired after a validation error | 0 |
| Time per extraction | 3.5 s mean (wall time 0.7 min) |
| Tool calls per extraction | 1.0 mean |
| Models reported by the API | `gpt-5.4-mini-2026-03-17` |
| API calls (from llm_calls) | 90, 0 failed, $0.1631 |

## Fields

| Field | Metric | Mean | Lowest - highest run | Precision | Recall |
|---|---|---|---|---|---|
| `title` | accuracy | **0.89** | 0.80 - 0.93 |  |  |
| `company` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `location` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `work_mode` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `seniority` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `years_of_experience` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `education` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `deadline` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `required_skills` | F1 | **0.86** | 0.81 - 0.92 | 0.77 | 0.99 |
| `nice_to_have_skills` | F1 | **0.81** | 0.74 - 0.89 | 1.00 | 0.68 |
| `all_skills` | F1 | **0.99** | 0.98 - 1.00 | 0.99 | 0.99 |
| `languages` | F1 | **0.81** | 0.62 - 0.95 | 0.81 | 0.81 |

## By kind of case

Means over the runs. Single values: accuracy over all eight single-value fields.

| Kind | Cases | Single values | Required skills F1 | Nice-to-have F1 | Languages F1 |
|---|---|---|---|---|---|
| agency | 1 | 1.00 | 0.87 | 0.67 | 1.00 |
| baseline | 1 | 1.00 | 1.00 | 1.00 | 1.00 |
| boilerplate | 1 | 0.88 | 1.00 | 1.00 | 1.00 |
| both-lists | 1 | 1.00 | 0.95 | 0.95 | 0.33 |
| deadline | 4 | 0.96 | 0.87 | 0.77 | 0.89 |
| education | 5 | 0.99 | 0.78 | 0.66 | 0.86 |
| granularity | 2 | 1.00 | 0.84 | 0.84 | 0.83 |
| hybrid | 9 | 0.99 | 0.89 | 0.85 | 0.82 |
| injection | 1 | 1.00 | 1.00 | 1.00 | 0.67 |
| location-format | 3 | 0.99 | 0.85 | 0.79 | 0.44 |
| non-english | 2 | 0.98 | 0.83 | 0.81 | 0.92 |
| onsite | 4 | 0.99 | 0.85 | 0.74 | 0.92 |
| optional-language | 4 | 0.97 | 0.95 | 0.90 | 0.89 |
| prose | 1 | 1.00 | 0.83 | 0.33 | 1.00 |
| qualifiers | 2 | 1.00 | 0.75 | 0.56 | 0.67 |
| remote | 2 | 0.98 | 0.79 | 0.74 | 0.33 |
| seniority-word | 4 | 0.97 | 0.79 | 0.63 | 0.75 |
| x-or-y | 13 | 0.98 | 0.84 | 0.79 | 0.78 |

## Errors by case

Left out on purpose: the held-out set is not for writing prompts.

## How to read this

- Every case was extracted 3 time(s); the same input can give a different answer (finding F8). Scores are the mean over the runs, with the worst and best run.
- Single values are an exact match, ignoring case and spacing; `null` only matches `null`. `education` only has to agree on whether a degree is asked for, and which level (bachelor, master, PhD).
- Lists are micro-averaged: matches, misses and extras are summed over all cases. A language matches only with the same level and the same required flag.
- `all_skills` ignores which list a skill is in. Where it is higher than the two lists, skills were found but filed in the wrong list (finding F3).
- A failed extraction counts as wrong on every field. Errors by case leave failed runs out, so their counts are out of the runs that returned an answer.
- The labels follow eval/LABELLING.md. Cases are synthetic, drafted with Claude and reviewed by a person.
