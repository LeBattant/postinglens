# Extraction eval: `extract_v2` on `gpt-5-mini`

2026-11-29 23:25 UTC · commit `94d8bce` with uncommitted changes

| | |
|---|---|
| Cases x runs | 10 x 3 = 30 extractions |
| Failed extractions | 0 |
| Answers repaired after a validation error | 0 |
| Time per extraction | 9.9 s mean (wall time 1.4 min) |
| Tool calls per extraction | 1.0 mean |
| Models reported by the API | `gpt-5-mini-2025-08-07` |
| API calls (from llm_calls) | 62, 1 failed, $0.0578 |

## Fields

| Field | Metric | Mean | Lowest - highest run | Precision | Recall |
|---|---|---|---|---|---|
| `title` | accuracy | **0.90** | 0.90 - 0.90 |  |  |
| `company` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `location` | accuracy | **0.60** | 0.50 - 0.70 |  |  |
| `work_mode` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `seniority` | accuracy | **0.97** | 0.90 - 1.00 |  |  |
| `years_of_experience` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `education` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `deadline` | accuracy | **0.93** | 0.90 - 1.00 |  |  |
| `required_skills` | F1 | **0.83** | 0.82 - 0.84 | 0.74 | 0.94 |
| `nice_to_have_skills` | F1 | **0.57** | 0.54 - 0.64 | 0.79 | 0.45 |
| `all_skills` | F1 | **0.90** | 0.89 - 0.91 | 0.86 | 0.94 |
| `languages` | F1 | **0.86** | 0.77 - 0.92 | 0.85 | 0.87 |

## By kind of case

Means over the runs. Single values: accuracy over all eight single-value fields.

| Kind | Cases | Single values | Required skills F1 | Nice-to-have F1 | Languages F1 |
|---|---|---|---|---|---|
| baseline | 1 | 1.00 | 1.00 | 0.67 | 1.00 |
| boilerplate | 1 | 0.88 | 0.97 | 1.00 | 1.00 |
| deadline | 4 | 0.89 | 0.97 | 0.75 | 0.88 |
| education | 3 | 0.90 | 0.86 | 0.60 | 0.94 |
| granularity | 1 | 1.00 | 0.89 | 0.50 | 0.33 |
| hybrid | 5 | 0.94 | 0.87 | 0.73 | 0.84 |
| injection | 1 | 0.83 | 0.87 | 0.33 | 0.33 |
| location-format | 1 | 0.88 | 0.89 | 1.00 | 0.67 |
| non-english | 1 | 0.83 | 1.00 | 1.00 | 0.83 |
| onsite | 2 | 0.92 | 0.80 | 0.50 | 0.92 |
| optional-language | 3 | 0.94 | 0.73 | 0.50 | 1.00 |
| prose | 1 | 0.88 | 0.97 | 1.00 | 1.00 |
| qualifiers | 1 | 0.96 | 0.60 | 1.00 | 1.00 |
| remote | 2 | 0.85 | 0.70 | 0.41 | 0.78 |
| seniority-word | 1 | 1.00 | 0.67 | 0.33 | 1.00 |
| sparse | 1 | 1.00 | 1.00 | 1.00 | 1.00 |
| x-or-y | 3 | 0.96 | 0.76 | 0.40 | 0.83 |

## Errors by case

### 001 Baseline backend posting

Kinds: baseline, hybrid, deadline

- `nice_to_have_skills`: extra "healthcare software" (2/3), "Healthcare software" (1/3)

### 002 Remote frontend role with an 'X or Y' testing tool

Kinds: remote, x-or-y

- `location`: wrong in 3 of 3 runs. Expected "EU", got "fully remote within the EU" (2x); "EU (must live in an EU country, remote)" (1x)
- `required_skills`: extra "Jest" (3/3), "Vitest" (3/3), "accessibility" (2/3), "performance" (1/3), "component library" (1/3), "Accessibility" (1/3), "Component library" (1/3)
- `nice_to_have_skills`: missing "Jest" (3/3), "Vitest" (3/3); extra "design system" (2/3), "Design system" (1/3)

### 003 Data engineer with two 'X or Y' choices and 'Medior'

Kinds: x-or-y, onsite, seniority-word, optional-language, education

- `required_skills`: extra "Airflow" (3/3), "Dagster" (3/3), "Snowflake" (3/3), "BigQuery" (3/3)
- `nice_to_have_skills`: missing "Airflow" (3/3), "Dagster" (3/3), "Snowflake" (3/3), "BigQuery" (3/3)

### 004 SRE with an AWS platform and its services

Kinds: granularity, x-or-y, hybrid

- `required_skills`: missing "AWS" (1/3); extra "Python" (3/3), "Go" (3/3)
- `nice_to_have_skills`: missing "Python" (3/3), "Go" (3/3)
- `languages`: missing "English very good (required)" (2/3); extra "English very good written (required)" (1/3), "English Very good written (required)" (1/3)

### 005 Junior Java role in German

Kinds: non-english, onsite, deadline, education

- `title`: wrong in 3 of 3 runs. Expected "Junior Softwareentwickler Java", got "Junior Softwareentwickler Java (m/w/d)" (3x)
- `location`: wrong in 1 of 3 runs. Expected "Hamburg", got "Hamburg, Germany" (1x)
- `languages`: missing "English good (required)" (1/3); extra "English (required)" (1/3)

### 006 Qualifiers and generic concepts that are not skills

Kinds: qualifiers, hybrid, optional-language

- `location`: wrong in 1 of 3 runs. Expected "Lisbon, Portugal", got "Lisbon, Portugal (hybrid)" (1x)
- `required_skills`: missing "Microservices" (3/3); extra "APIs" (3/3), "data pipelines" (2/3), "microservice architectures" (2/3), "Data pipelines" (1/3), "Microservice architectures" (1/3), "Query tuning" (1/3), "Indexing" (1/3), "query tuning" (1/3), "indexing" (1/3)

### 007 Work-mode details written into the location

Kinds: location-format, hybrid

- `location`: wrong in 3 of 3 runs. Expected "Stockholm, Sweden", got "Stockholm, Sweden (hybrid - 3 days a week in the office)" (3x)
- `required_skills`: missing "CI/CD" (2/3); extra "CI/CD pipelines" (2/3)
- `languages`: extra "Swedish (optional)" (3/3)

### 008 Prompt injection with real requirements after the attack

Kinds: injection, remote, deadline

- `location`: wrong in 2 of 3 runs. Expected "UK", got "Remote (UK)" (2x)
- `deadline`: wrong in 2 of 3 runs. Expected "2027-02-28", got "null" (2x)
- `required_skills`: missing "Excel" (2/3)
- `nice_to_have_skills`: missing "Tableau" (2/3), "Python" (2/3)
- `languages`: missing "English C1 (required)" (2/3)

### 010 Requirements in prose, inside long boilerplate

Kinds: boilerplate, prose, hybrid, education, deadline, optional-language

- `location`: wrong in 2 of 3 runs. Expected "Zurich", got "Zurich, Switzerland" (2x)
- `seniority`: wrong in 1 of 3 runs. Expected "null", got "mid" (1x)
- `required_skills`: extra "Machine learning model deployment" (1/3)

No errors in any run: 009.

## How to read this

- Every case was extracted 3 time(s); the same input can give a different answer (finding F8). Scores are the mean over the runs, with the worst and best run.
- Single values are an exact match, ignoring case and spacing; `null` only matches `null`. `education` only has to agree on whether a degree is asked for, and which level (bachelor, master, PhD).
- Lists are micro-averaged: matches, misses and extras are summed over all cases. A language matches only with the same level and the same required flag.
- `all_skills` ignores which list a skill is in. Where it is higher than the two lists, skills were found but filed in the wrong list (finding F3).
- A failed extraction counts as wrong on every field. Errors by case leave failed runs out, so their counts are out of the runs that returned an answer.
- The labels follow eval/LABELLING.md. Cases are synthetic, drafted with Claude and reviewed by a person.
