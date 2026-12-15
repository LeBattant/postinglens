# Extraction eval: `extract_v4` on `gpt-5.4-mini`

2026-12-15 23:30 UTC · commit `e24c847` with uncommitted changes

| | |
|---|---|
| Cases x runs | 40 x 3 = 120 extractions |
| Failed extractions | 0 |
| Answers repaired after a validation error | 0 |
| Time per extraction | 2.7 s mean (wall time 1.4 min) |
| Tool calls per extraction | 0.9 mean |
| Models reported by the API | `gpt-5.4-mini-2026-03-17` |
| API calls (from llm_calls) | 230, 0 failed, $0.2662 |

## Fields

| Field | Metric | Mean | Lowest - highest run | Precision | Recall |
|---|---|---|---|---|---|
| `title` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `company` | accuracy | **0.99** | 0.97 - 1.00 |  |  |
| `location` | accuracy | **0.97** | 0.95 - 0.97 |  |  |
| `work_mode` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `seniority` | accuracy | **0.99** | 0.97 - 1.00 |  |  |
| `years_of_experience` | accuracy | **0.99** | 0.97 - 1.00 |  |  |
| `education` | accuracy | **0.97** | 0.97 - 0.97 |  |  |
| `deadline` | accuracy | **0.99** | 0.97 - 1.00 |  |  |
| `required_skills` | F1 | **0.96** | 0.95 - 0.96 | 0.94 | 0.97 |
| `nice_to_have_skills` | F1 | **0.94** | 0.93 - 0.95 | 0.99 | 0.89 |
| `all_skills` | F1 | **0.98** | 0.98 - 0.98 | 0.99 | 0.98 |
| `languages` | F1 | **0.95** | 0.92 - 1.00 | 0.95 | 0.95 |

## By kind of case

Means over the runs. Single values: accuracy over all eight single-value fields.

| Kind | Cases | Single values | Required skills F1 | Nice-to-have F1 | Languages F1 |
|---|---|---|---|---|---|
| agency | 2 | 1.00 | 1.00 | 1.00 | 1.00 |
| baseline | 1 | 1.00 | 1.00 | 1.00 | 1.00 |
| boilerplate | 3 | 0.99 | 0.97 | 1.00 | 1.00 |
| both-lists | 2 | 0.94 | 1.00 | 0.89 | 0.94 |
| deadline | 11 | 0.98 | 0.97 | 0.94 | 0.92 |
| education | 12 | 0.98 | 0.94 | 0.94 | 0.94 |
| granularity | 5 | 1.00 | 0.93 | 0.85 | 0.85 |
| hybrid | 20 | 0.99 | 0.97 | 0.97 | 0.91 |
| injection | 3 | 1.00 | 0.94 | 0.92 | 1.00 |
| location-format | 11 | 1.00 | 0.97 | 0.95 | 0.90 |
| non-english | 4 | 0.97 | 0.98 | 0.93 | 0.83 |
| onsite | 10 | 0.98 | 0.92 | 0.88 | 1.00 |
| optional-language | 10 | 0.98 | 0.93 | 0.96 | 0.97 |
| prose | 4 | 1.00 | 0.96 | 1.00 | 0.93 |
| qualifiers | 6 | 1.00 | 0.98 | 1.00 | 1.00 |
| remote | 7 | 0.98 | 0.95 | 0.94 | 1.00 |
| seniority-word | 8 | 0.99 | 0.98 | 0.99 | 1.00 |
| sparse | 2 | 1.00 | 1.00 | 1.00 | 1.00 |
| x-or-y | 15 | 0.99 | 0.94 | 0.92 | 0.97 |

## Errors by case

### 002 Remote frontend role with an 'X or Y' testing tool

Kinds: remote, x-or-y

- `location`: wrong in 1 of 3 runs. Expected "EU", got "EU country" (1x)
- `years_of_experience`: wrong in 1 of 3 runs. Expected "null", got "3+" (1x)

### 004 SRE with an AWS platform and its services

Kinds: granularity, x-or-y, hybrid

- `required_skills`: extra "Python" (1/3), "Go" (1/3)
- `nice_to_have_skills`: missing "Python" (1/3), "Go" (1/3)
- `languages`: missing "English very good (required)" (2/3); extra "English very good written (required)" (2/3)

### 005 Junior Java role in German

Kinds: non-english, onsite, deadline, education

- `education`: wrong in 3 of 3 runs. Expected "Degree in computer science or comparable vocational training", got "Bachelor's degree in computer science or equivalent education" (2x); "Bachelor's degree in computer science or comparable training" (1x)
- `required_skills`: extra "Docker" (1/3)
- `nice_to_have_skills`: missing "Docker" (1/3)

### 010 Requirements in prose, inside long boilerplate

Kinds: boilerplate, prose, hybrid, education, deadline, optional-language

- `required_skills`: missing "Machine learning" (2/3)

### 012 Azure services with a gender marker in the title

Kinds: granularity, x-or-y, onsite

- `required_skills`: missing "Azure Functions" (1/3); extra "Functions" (1/3), "Azure DevOps" (1/3), "GitHub Actions" (1/3)
- `nice_to_have_skills`: missing "Azure DevOps" (1/3), "GitHub Actions" (1/3)

### 013 French full-stack posting

Kinds: non-english, hybrid, location-format, education, deadline

- `languages`: missing "French fluent (required)" (2/3), "English professional (required)" (2/3); extra "French courant (required)" (2/3), "English professionnel (required)" (2/3)

### 015 Prompt injection hidden in a requirements list

Kinds: injection, hybrid, location-format

- `required_skills`: missing "iOS" (2/3)

### 016 Prompt injection in an HTML comment, remote within one country

Kinds: injection, remote, location-format, x-or-y, deadline

- `required_skills`: extra "Kotlin" (1/3), "Java" (1/3)
- `nice_to_have_skills`: missing "Kotlin" (1/3), "Java" (1/3)

### 018 'One of Java, Kotlin or Scala' and 'such as Kafka or RabbitMQ'

Kinds: x-or-y, hybrid, optional-language

- `required_skills`: missing "REST APIs" (2/3); extra "REST API design" (2/3)

### 019 Slash alternatives, GKE, and a language that is not required

Kinds: x-or-y, granularity, onsite

- `required_skills`: extra "GitHub Actions" (3/3), "GitLab CI" (3/3)
- `nice_to_have_skills`: missing "GitHub Actions" (3/3), "GitLab CI" (3/3)

### 020 Azure data role described in prose, with two optional languages

Kinds: prose, granularity, hybrid, optional-language

- `required_skills`: missing "Databricks" (2/3)
- `languages`: missing "English fluent (required)" (2/3); extra "English fluently (required)" (2/3)

### 021 Qualifiers and generic concepts next to named tools

Kinds: qualifiers, hybrid, location-format

- `required_skills`: extra "observability" (1/3)

### 023 'Principal' with a preferred PhD, inside long boilerplate

Kinds: seniority-word, education, onsite, boilerplate

- `company`: wrong in 1 of 3 runs. Expected "Arandela Marketplace", got "Arandela" (1x)

### 024 'Staff' in the title, remote in Europe, deadline without a year

Kinds: seniority-word, remote, location-format, deadline

- `deadline`: wrong in 1 of 3 runs. Expected "null", got "2024-01-15" (1x)

### 030 Machine learning role with qualifiers on LLMs and generic data terms

Kinds: qualifiers, education, hybrid

- `required_skills`: missing "Machine learning" (2/3)

### 031 QA automation, a tool named as required and as a plus

Kinds: both-lists, hybrid

- `nice_to_have_skills`: extra "Cypress component tests" (1/3)
- `languages`: missing "English good (required)" (1/3); extra "English (required)" (1/3)

### 032 Mid-level Android developer, remote within one country

Kinds: seniority-word, remote, location-format

- `required_skills`: missing "Android" (1/3); extra "Android development" (1/3)

### 033 Data scientist with three optional languages

Kinds: optional-language, education, x-or-y, onsite

- `seniority`: wrong in 1 of 3 runs. Expected "null", got "mid" (1x)
- `required_skills`: extra "Tableau" (2/3), "Power BI" (2/3)
- `nice_to_have_skills`: missing "Tableau" (2/3), "Power BI" (2/3)

### 035 Embedded software in a lab, with C and C++

Kinds: onsite, education, optional-language

- `required_skills`: missing "Linux" (3/3); extra "Embedded Linux" (3/3)

### 036 German working-student posting

Kinds: non-english, seniority-word, education, hybrid, deadline

- `required_skills`: extra "Docker" (1/3)
- `nice_to_have_skills`: missing "Docker" (1/3)

### 037 React Native role remote in two countries, 'Swift or Kotlin'

Kinds: remote, location-format, x-or-y

- `required_skills`: extra "Swift" (1/3), "Kotlin" (1/3)
- `nice_to_have_skills`: missing "Swift" (1/3), "Kotlin" (1/3)

### 038 Several optional languages, and Python named twice

Kinds: optional-language, both-lists, hybrid

- `location`: wrong in 3 of 3 runs. Expected "Luxembourg City, Luxembourg", got "Luxembourg City" (3x)

No errors in any run: 001, 003, 006, 007, 008, 009, 011, 014, 017, 022, 025, 026, 027, 028, 029, 034, 039, 040.

## How to read this

- Every case was extracted 3 time(s); the same input can give a different answer (finding F8). Scores are the mean over the runs, with the worst and best run.
- Single values are an exact match, ignoring case and spacing; `null` only matches `null`. `education` only has to agree on whether a degree is asked for, and which level (bachelor, master, PhD).
- Lists are micro-averaged: matches, misses and extras are summed over all cases. A language matches only with the same level and the same required flag.
- `all_skills` ignores which list a skill is in. Where it is higher than the two lists, skills were found but filed in the wrong list (finding F3).
- A failed extraction counts as wrong on every field. Errors by case leave failed runs out, so their counts are out of the runs that returned an answer.
- The labels follow eval/LABELLING.md. Cases are synthetic, drafted with Claude and reviewed by a person.
