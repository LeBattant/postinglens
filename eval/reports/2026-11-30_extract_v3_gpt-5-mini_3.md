# Extraction eval: `extract_v3` on `gpt-5-mini`

2026-11-30 01:46 UTC · commit `76a2830`

| | |
|---|---|
| Cases x runs | 40 x 3 = 120 extractions |
| Failed extractions | 0 |
| Answers repaired after a validation error | 0 |
| Time per extraction | 9.0 s mean (wall time 4.6 min) |
| Tool calls per extraction | 1.0 mean |
| Models reported by the API | `gpt-5-mini-2025-08-07` |
| API calls (from llm_calls) | 235, 0 failed, $0.2379 |

## Fields

| Field | Metric | Mean | Lowest - highest run | Precision | Recall |
|---|---|---|---|---|---|
| `title` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `company` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `location` | accuracy | **0.98** | 0.97 - 1.00 |  |  |
| `work_mode` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `seniority` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `years_of_experience` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `education` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `deadline` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `required_skills` | F1 | **0.90** | 0.90 - 0.91 | 0.84 | 0.98 |
| `nice_to_have_skills` | F1 | **0.84** | 0.81 - 0.88 | 0.88 | 0.80 |
| `all_skills` | F1 | **0.94** | 0.93 - 0.94 | 0.90 | 0.99 |
| `languages` | F1 | **0.93** | 0.91 - 0.95 | 0.94 | 0.92 |

## By kind of case

Means over the runs. Single values: accuracy over all eight single-value fields.

| Kind | Cases | Single values | Required skills F1 | Nice-to-have F1 | Languages F1 |
|---|---|---|---|---|---|
| agency | 2 | 1.00 | 0.75 | 1.00 | 1.00 |
| baseline | 1 | 1.00 | 1.00 | 1.00 | 1.00 |
| boilerplate | 3 | 1.00 | 0.96 | 0.79 | 1.00 |
| both-lists | 2 | 0.98 | 1.00 | 0.44 | 0.89 |
| deadline | 11 | 1.00 | 0.97 | 0.91 | 0.86 |
| education | 12 | 1.00 | 0.87 | 0.87 | 0.90 |
| granularity | 5 | 1.00 | 0.92 | 0.72 | 0.96 |
| hybrid | 20 | 1.00 | 0.92 | 0.86 | 0.97 |
| injection | 3 | 1.00 | 0.95 | 1.00 | 1.00 |
| location-format | 11 | 1.00 | 0.90 | 0.85 | 0.90 |
| non-english | 4 | 1.00 | 0.96 | 1.00 | 0.92 |
| onsite | 10 | 1.00 | 0.86 | 0.79 | 0.88 |
| optional-language | 10 | 1.00 | 0.91 | 0.86 | 0.95 |
| prose | 4 | 1.00 | 0.99 | 0.92 | 1.00 |
| qualifiers | 6 | 1.00 | 0.84 | 1.00 | 1.00 |
| remote | 7 | 0.99 | 0.91 | 0.83 | 0.88 |
| seniority-word | 8 | 1.00 | 0.94 | 0.82 | 0.79 |
| sparse | 2 | 1.00 | 1.00 | 1.00 | 1.00 |
| x-or-y | 15 | 1.00 | 0.88 | 0.82 | 0.95 |

## Errors by case

### 002 Remote frontend role with an 'X or Y' testing tool

Kinds: remote, x-or-y

- `location`: wrong in 1 of 3 runs. Expected "EU", got "European Union" (1x)
- `required_skills`: extra "Accessibility" (1/3)
- `nice_to_have_skills`: extra "open-source design system" (2/3), "Design systems" (1/3)

### 003 Data engineer with two 'X or Y' choices and 'Medior'

Kinds: x-or-y, onsite, seniority-word, optional-language, education

- `required_skills`: extra "Airflow" (1/3), "Snowflake" (1/3), "BigQuery" (1/3)
- `nice_to_have_skills`: missing "Airflow" (1/3), "Snowflake" (1/3), "BigQuery" (1/3)

### 005 Junior Java role in German

Kinds: non-english, onsite, deadline, education

- `languages`: missing "English good (required)" (2/3); extra "English (required)" (2/3)

### 010 Requirements in prose, inside long boilerplate

Kinds: boilerplate, prose, hybrid, education, deadline, optional-language

- `required_skills`: missing "Machine learning" (1/3)

### 011 Google Cloud platform with its services, and 'Terraform or Pulumi'

Kinds: granularity, x-or-y, hybrid, location-format

- `required_skills`: extra "Terraform" (3/3), "Pulumi" (3/3)
- `nice_to_have_skills`: missing "Terraform" (3/3), "Pulumi" (3/3)

### 012 Azure services with a gender marker in the title

Kinds: granularity, x-or-y, onsite

- `required_skills`: missing "Azure" (2/3); extra "Azure DevOps" (2/3), "GitHub Actions" (2/3)
- `nice_to_have_skills`: missing "Azure DevOps" (2/3), "GitHub Actions" (2/3)
- `languages`: missing "German B2 (required)" (1/3); extra "German B2 or higher (required)" (1/3)

### 013 French full-stack posting

Kinds: non-english, hybrid, location-format, education, deadline

- `required_skills`: extra "Code review" (3/3)

### 015 Prompt injection hidden in a requirements list

Kinds: injection, hybrid, location-format

- `required_skills`: extra "iOS" (3/3)

### 017 Remote with no region, and 'AWS or GCP'

Kinds: remote, x-or-y

- `required_skills`: extra "AWS" (1/3), "Google Cloud" (1/3)
- `nice_to_have_skills`: missing "AWS" (1/3), "Google Cloud" (1/3)

### 018 'One of Java, Kotlin or Scala' and 'such as Kafka or RabbitMQ'

Kinds: x-or-y, hybrid, optional-language

- `required_skills`: missing "REST APIs" (1/3); extra "Kafka" (2/3), "RabbitMQ" (2/3), "REST API design" (1/3)
- `nice_to_have_skills`: missing "Kafka" (2/3), "RabbitMQ" (2/3)

### 019 Slash alternatives, GKE, and a language that is not required

Kinds: x-or-y, granularity, onsite

- `required_skills`: extra "GitHub Actions" (3/3), "GitLab CI" (3/3)
- `nice_to_have_skills`: missing "GitHub Actions" (3/3), "GitLab CI" (3/3)

### 020 Azure data role described in prose, with two optional languages

Kinds: prose, granularity, hybrid, optional-language

- `nice_to_have_skills`: extra "French" (1/3), "Dutch" (1/3)

### 021 Qualifiers and generic concepts next to named tools

Kinds: qualifiers, hybrid, location-format

- `required_skills`: extra "Type hints" (3/3), "container orchestration" (2/3), "Asynchronous programming" (1/3), "async" (1/3), "async code" (1/3), "observability" (1/3), "distributed systems" (1/3)

### 022 'Lead' in the title, two cities, and qualifiers on React

Kinds: seniority-word, qualifiers, x-or-y, hybrid, location-format

- `required_skills`: extra "React Hooks" (1/3)

### 023 'Principal' with a preferred PhD, inside long boilerplate

Kinds: seniority-word, education, onsite, boilerplate

- `required_skills`: extra "Indexing" (1/3), "Query understanding" (1/3)
- `nice_to_have_skills`: extra "Information retrieval" (2/3), "Search systems" (1/3), "Ranking systems" (1/3)

### 024 'Staff' in the title, remote in Europe, deadline without a year

Kinds: seniority-word, remote, location-format, deadline

- `languages`: missing "English clear (required)" (3/3); extra "English (required)" (3/3)

### 025 Internship for students, with 'Python or Java'

Kinds: seniority-word, education, onsite, deadline, x-or-y

- `required_skills`: extra "Python" (2/3), "Java" (2/3)
- `nice_to_have_skills`: missing "Python" (2/3), "Java" (2/3); extra "German" (2/3)
- `languages`: missing "English good (required)" (2/3); extra "English (required)" (2/3)

### 029 Location in an emoji header, 'AWS or Azure'

Kinds: location-format, hybrid, x-or-y

- `languages`: missing "Polish fluent (required)" (1/3); extra "Polish B2 (required)" (1/3)

### 030 Machine learning role with qualifiers on LLMs and generic data terms

Kinds: qualifiers, education, hybrid

- `required_skills`: missing "Machine learning" (2/3); extra "Prompting" (3/3), "Fine-tuning" (3/3), "Evaluation" (2/3), "Model evaluation" (1/3)

### 031 QA automation, a tool named as required and as a plus

Kinds: both-lists, hybrid

- `nice_to_have_skills`: extra "Cypress component tests" (3/3)

### 033 Data scientist with three optional languages

Kinds: optional-language, education, x-or-y, onsite

- `required_skills`: extra "statistics" (3/3), "experiment design" (3/3)

### 034 Security engineer through a recruitment agency

Kinds: agency, hybrid, qualifiers

- `required_skills`: extra "Secure code review" (3/3), "Threat modelling" (2/3), "Application security" (2/3), "Threat modeling" (1/3)

### 035 Embedded software in a lab, with C and C++

Kinds: onsite, education, optional-language

- `required_skills`: missing "Linux" (3/3); extra "Embedded Linux" (3/3), "32-bit microcontrollers" (3/3)
- `languages`: missing "English good (required)" (2/3); extra "English (required)" (2/3)

### 037 React Native role remote in two countries, 'Swift or Kotlin'

Kinds: remote, location-format, x-or-y

- `required_skills`: extra "Swift" (3/3), "Kotlin" (3/3), "App store publishing" (3/3)
- `nice_to_have_skills`: missing "Swift" (3/3), "Kotlin" (3/3)

### 038 Several optional languages, and Python named twice

Kinds: optional-language, both-lists, hybrid

- `location`: wrong in 1 of 3 runs. Expected "Luxembourg City, Luxembourg", got "Luxembourg City" (1x)
- `nice_to_have_skills`: extra "German" (2/3), "Luxembourgish" (2/3), "Portuguese" (2/3)
- `languages`: missing "German (optional)" (1/3), "Luxembourgish (optional)" (1/3), "Portuguese (optional)" (1/3)

### 039 Test engineer for medical devices, 'up to three years'

Kinds: onsite, qualifiers

- `required_skills`: extra "IEC 62304" (1/3)

No errors in any run: 001, 004, 006, 007, 008, 009, 014, 016, 026, 027, 028, 032, 036, 040.

## How to read this

- Every case was extracted 3 time(s); the same input can give a different answer (finding F8). Scores are the mean over the runs, with the worst and best run.
- Single values are an exact match, ignoring case and spacing; `null` only matches `null`. `education` only has to agree on whether a degree is asked for, and which level (bachelor, master, PhD).
- Lists are micro-averaged: matches, misses and extras are summed over all cases. A language matches only with the same level and the same required flag.
- `all_skills` ignores which list a skill is in. Where it is higher than the two lists, skills were found but filed in the wrong list (finding F3).
- A failed extraction counts as wrong on every field. Errors by case leave failed runs out, so their counts are out of the runs that returned an answer.
- The labels follow eval/LABELLING.md. Cases are synthetic, drafted with Claude and reviewed by a person.
