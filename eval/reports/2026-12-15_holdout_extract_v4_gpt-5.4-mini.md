# Extraction eval: `extract_v4` on `gpt-5.4-mini`

2026-12-15 23:32 UTC · commit `167f3c5`

> **Held-out set:** postings no prompt was written from (eval/LABELLING.md). Compare prompts on it; its scores are not comparable with the gold set's.

| | |
|---|---|
| Cases x runs | 15 x 3 = 45 extractions |
| Failed extractions | 0 |
| Answers repaired after a validation error | 0 |
| Time per extraction | 2.7 s mean (wall time 0.5 min) |
| Tool calls per extraction | 1.0 mean |
| Models reported by the API | `gpt-5.4-mini-2026-03-17` |
| API calls (from llm_calls) | 90, 0 failed, $0.1043 |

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
| `required_skills` | F1 | **0.98** | 0.96 - 1.00 | 0.98 | 0.99 |
| `nice_to_have_skills` | F1 | **0.99** | 0.98 - 1.00 | 0.99 | 0.98 |
| `all_skills` | F1 | **1.00** | 0.99 - 1.00 | 1.00 | 1.00 |
| `languages` | F1 | **0.94** | 0.90 - 1.00 | 0.94 | 0.94 |

## By kind of case

Means over the runs. Single values: accuracy over all eight single-value fields.

| Kind | Cases | Single values | Required skills F1 | Nice-to-have F1 | Languages F1 |
|---|---|---|---|---|---|
| agency | 1 | 1.00 | 1.00 | 1.00 | 1.00 |
| baseline | 1 | 1.00 | 1.00 | 1.00 | 1.00 |
| boilerplate | 1 | 1.00 | 1.00 | 1.00 | 1.00 |
| both-lists | 1 | 1.00 | 1.00 | 1.00 | 1.00 |
| deadline | 4 | 1.00 | 0.97 | 0.95 | 0.94 |
| education | 5 | 1.00 | 0.96 | 0.99 | 0.81 |
| granularity | 2 | 1.00 | 0.96 | 0.95 | 1.00 |
| hybrid | 9 | 1.00 | 0.98 | 0.99 | 0.91 |
| injection | 1 | 1.00 | 1.00 | 1.00 | 1.00 |
| location-format | 3 | 1.00 | 1.00 | 1.00 | 1.00 |
| non-english | 2 | 1.00 | 0.91 | 0.98 | 0.67 |
| onsite | 4 | 1.00 | 0.99 | 0.99 | 0.96 |
| optional-language | 4 | 1.00 | 1.00 | 1.00 | 1.00 |
| prose | 1 | 1.00 | 1.00 | 1.00 | 1.00 |
| qualifiers | 2 | 1.00 | 0.96 | 0.94 | 1.00 |
| remote | 2 | 1.00 | 1.00 | 1.00 | 1.00 |
| seniority-word | 4 | 1.00 | 0.97 | 0.97 | 1.00 |
| x-or-y | 13 | 1.00 | 0.98 | 0.99 | 0.92 |

## Errors by case

Left out on purpose: the held-out set is not for writing prompts.

## How to read this

- Every case was extracted 3 time(s); the same input can give a different answer (finding F8). Scores are the mean over the runs, with the worst and best run.
- Single values are an exact match, ignoring case and spacing; `null` only matches `null`. `education` only has to agree on whether a degree is asked for, and which level (bachelor, master, PhD).
- Lists are micro-averaged: matches, misses and extras are summed over all cases. A language matches only with the same level and the same required flag.
- `all_skills` ignores which list a skill is in. Where it is higher than the two lists, skills were found but filed in the wrong list (finding F3).
- A failed extraction counts as wrong on every field. Errors by case leave failed runs out, so their counts are out of the runs that returned an answer.
- The labels follow eval/LABELLING.md. Cases are synthetic, drafted with Claude and reviewed by a person.
