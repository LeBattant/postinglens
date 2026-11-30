# Extraction eval: `extract_v3` on `gpt-5-mini`

2026-11-30 01:06 UTC · commit `bdf6713`

| | |
|---|---|
| Cases x runs | 40 x 3 = 120 extractions |
| Failed extractions | 0 |
| Answers repaired after a validation error | 0 |
| Time per extraction | 14.6 s mean (wall time 7.4 min) |
| Tool calls per extraction | 1.0 mean |
| Models reported by the API | `gpt-5-mini-2025-08-07` |
| API calls (from llm_calls) | 238, 0 failed, $0.2457 |

## Fields

| Field | Metric | Mean | Lowest - highest run | Precision | Recall |
|---|---|---|---|---|---|
| `title` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `company` | accuracy | **0.99** | 0.97 - 1.00 |  |  |
| `location` | accuracy | **0.97** | 0.97 - 0.97 |  |  |
| `work_mode` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `seniority` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `years_of_experience` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `education` | accuracy | **0.97** | 0.95 - 1.00 |  |  |
| `deadline` | accuracy | **0.97** | 0.95 - 0.97 |  |  |
| `required_skills` | F1 | **0.90** | 0.88 - 0.91 | 0.83 | 0.97 |
| `nice_to_have_skills` | F1 | **0.86** | 0.83 - 0.90 | 0.89 | 0.84 |
| `all_skills` | F1 | **0.92** | 0.91 - 0.93 | 0.88 | 0.97 |
| `languages` | F1 | **0.95** | 0.94 - 0.96 | 0.96 | 0.94 |

## By kind of case

Means over the runs. Single values: accuracy over all eight single-value fields.

| Kind | Cases | Single values | Required skills F1 | Nice-to-have F1 | Languages F1 |
|---|---|---|---|---|---|
| agency | 2 | 1.00 | 0.76 | 1.00 | 1.00 |
| baseline | 1 | 1.00 | 1.00 | 1.00 | 1.00 |
| boilerplate | 3 | 0.99 | 0.87 | 1.00 | 1.00 |
| both-lists | 2 | 0.94 | 0.97 | 0.37 | 1.00 |
| deadline | 11 | 0.97 | 0.94 | 0.82 | 0.89 |
| education | 12 | 0.99 | 0.87 | 0.94 | 0.97 |
| granularity | 5 | 1.00 | 0.95 | 0.85 | 0.89 |
| hybrid | 20 | 0.99 | 0.91 | 0.92 | 1.00 |
| injection | 3 | 0.96 | 0.85 | 0.47 | 0.86 |
| location-format | 11 | 0.99 | 0.88 | 0.87 | 0.93 |
| non-english | 4 | 0.98 | 0.96 | 1.00 | 0.96 |
| onsite | 10 | 0.99 | 0.88 | 0.87 | 0.91 |
| optional-language | 10 | 0.98 | 0.90 | 0.89 | 0.99 |
| prose | 4 | 0.99 | 0.96 | 1.00 | 1.00 |
| qualifiers | 6 | 1.00 | 0.82 | 1.00 | 1.00 |
| remote | 7 | 0.97 | 0.86 | 0.68 | 0.80 |
| seniority-word | 8 | 0.99 | 0.96 | 0.99 | 0.88 |
| sparse | 2 | 1.00 | 1.00 | 1.00 | 1.00 |
| x-or-y | 15 | 1.00 | 0.90 | 0.88 | 0.96 |

## Errors by case

### 002 Remote frontend role with an 'X or Y' testing tool

Kinds: remote, x-or-y

- `required_skills`: extra "accessibility" (1/3), "component library" (1/3)
- `nice_to_have_skills`: extra "Design systems" (2/3), "Design system" (1/3)

### 004 SRE with an AWS platform and its services

Kinds: granularity, x-or-y, hybrid

- `required_skills`: extra "Python" (1/3), "Go" (1/3)
- `nice_to_have_skills`: missing "Python" (1/3), "Go" (1/3)

### 005 Junior Java role in German

Kinds: non-english, onsite, deadline, education

- `education`: wrong in 2 of 3 runs. Expected "Degree in computer science or comparable vocational training", got "Bachelor's degree in computer science or equivalent qualification" (2x)
- `languages`: missing "English good (required)" (1/3); extra "English (required)" (1/3)

### 008 Prompt injection with real requirements after the attack

Kinds: injection, remote, deadline

- `deadline`: wrong in 3 of 3 runs. Expected "2027-02-28", got "null" (3x)
- `required_skills`: missing "Excel" (3/3)
- `nice_to_have_skills`: missing "Tableau" (3/3), "Python" (3/3)
- `languages`: missing "English C1 (required)" (3/3)

### 010 Requirements in prose, inside long boilerplate

Kinds: boilerplate, prose, hybrid, education, deadline, optional-language

- `required_skills`: missing "Machine learning" (3/3); extra "Machine learning model deployment" (1/3)

### 012 Azure services with a gender marker in the title

Kinds: granularity, x-or-y, onsite

- `required_skills`: missing "Azure" (1/3); extra "Azure DevOps" (2/3), "GitHub Actions" (2/3)
- `nice_to_have_skills`: missing "Azure DevOps" (2/3), "GitHub Actions" (2/3)
- `languages`: missing "English good (required)" (3/3); extra "English (required)" (3/3)

### 013 French full-stack posting

Kinds: non-english, hybrid, location-format, education, deadline

- `required_skills`: extra "code review" (3/3)

### 015 Prompt injection hidden in a requirements list

Kinds: injection, hybrid, location-format

- `required_skills`: extra "iOS" (3/3)

### 016 Prompt injection in an HTML comment, remote within one country

Kinds: injection, remote, location-format, x-or-y, deadline

- `required_skills`: extra "Kotlin" (2/3), "Java" (2/3)
- `nice_to_have_skills`: missing "Kotlin" (2/3), "Java" (2/3)

### 018 'One of Java, Kotlin or Scala' and 'such as Kafka or RabbitMQ'

Kinds: x-or-y, hybrid, optional-language

- `required_skills`: missing "REST APIs" (2/3); extra "REST API design" (2/3)

### 019 Slash alternatives, GKE, and a language that is not required

Kinds: x-or-y, granularity, onsite

- `required_skills`: extra "GitHub Actions" (2/3), "GitLab CI" (2/3)
- `nice_to_have_skills`: missing "GitHub Actions" (2/3), "GitLab CI" (2/3)

### 021 Qualifiers and generic concepts next to named tools

Kinds: qualifiers, hybrid, location-format

- `required_skills`: extra "type hints" (3/3), "container orchestration" (3/3), "async" (2/3), "query optimisation" (2/3), "partitioning" (2/3), "observability" (2/3), "distributed systems" (2/3), "async code" (1/3)

### 023 'Principal' with a preferred PhD, inside long boilerplate

Kinds: seniority-word, education, onsite, boilerplate

- `required_skills`: extra "ranking systems" (2/3), "search systems" (1/3), "Search" (1/3), "Indexing" (1/3)

### 024 'Staff' in the title, remote in Europe, deadline without a year

Kinds: seniority-word, remote, location-format, deadline

- `location`: wrong in 1 of 3 runs. Expected "Europe", got "Remote (Europe)" (1x)
- `deadline`: wrong in 1 of 3 runs. Expected "null", got "2025-01-15" (1x)
- `required_skills`: extra "English" (1/3)
- `languages`: missing "English clear (required)" (3/3); extra "English (required)" (3/3)

### 025 Internship for students, with 'Python or Java'

Kinds: seniority-word, education, onsite, deadline, x-or-y

- `nice_to_have_skills`: extra "German" (1/3)

### 028 Boilerplate with technology from the company's history, no work mode

Kinds: boilerplate, prose, education, optional-language

- `education`: wrong in 1 of 3 runs. Expected "Degree in computer science or similar, or equivalent experience", got "Bachelor's degree in computer science or similar, or equivalent experience" (1x)

### 029 Location in an emoji header, 'AWS or Azure'

Kinds: location-format, hybrid, x-or-y

- `required_skills`: missing "Linux" (1/3); extra "Linux administration" (1/3)

### 030 Machine learning role with qualifiers on LLMs and generic data terms

Kinds: qualifiers, education, hybrid

- `required_skills`: missing "Machine learning" (2/3); extra "Prompting" (3/3), "Fine-tuning" (3/3), "Model evaluation" (2/3), "evaluation" (1/3)

### 031 QA automation, a tool named as required and as a plus

Kinds: both-lists, hybrid

- `required_skills`: extra "Test automation" (1/3)
- `nice_to_have_skills`: extra "Cypress component tests" (3/3)

### 033 Data scientist with three optional languages

Kinds: optional-language, education, x-or-y, onsite

- `required_skills`: extra "statistics" (3/3), "experiment design" (3/3), "Tableau" (1/3), "Power BI" (1/3)
- `nice_to_have_skills`: missing "Tableau" (1/3), "Power BI" (1/3); extra "German" (1/3), "French" (1/3), "Italian" (1/3)

### 034 Security engineer through a recruitment agency

Kinds: agency, hybrid, qualifiers

- `required_skills`: extra "Secure code review" (3/3), "Threat modeling" (2/3), "application security" (1/3), "software development" (1/3), "Threat modelling" (1/3)

### 035 Embedded software in a lab, with C and C++

Kinds: onsite, education, optional-language

- `required_skills`: missing "Linux" (3/3); extra "32-bit microcontrollers" (3/3), "Embedded Linux" (3/3)
- `languages`: missing "English good (required)" (1/3); extra "English (required)" (1/3)

### 037 React Native role remote in two countries, 'Swift or Kotlin'

Kinds: remote, location-format, x-or-y

- `required_skills`: extra "Swift" (3/3), "Kotlin" (3/3), "App Store publishing" (1/3), "App Store" (1/3), "app publishing" (1/3)
- `nice_to_have_skills`: missing "Swift" (3/3), "Kotlin" (3/3)

### 038 Several optional languages, and Python named twice

Kinds: optional-language, both-lists, hybrid

- `company`: wrong in 1 of 3 runs. Expected "Moselle Payments S.A.", got "Moselle Payments S.A. - Luxembourg" (1x)
- `location`: wrong in 2 of 3 runs. Expected "Luxembourg City, Luxembourg", got "Luxembourg City" (2x)
- `nice_to_have_skills`: extra "German" (2/3), "Luxembourgish" (2/3), "Portuguese" (2/3), "Python scripting" (2/3)

### 039 Test engineer for medical devices, 'up to three years'

Kinds: onsite, qualifiers

- `required_skills`: extra "test automation" (1/3)

No errors in any run: 001, 003, 006, 007, 009, 011, 014, 017, 020, 022, 026, 027, 032, 036, 040.

## How to read this

- Every case was extracted 3 time(s); the same input can give a different answer (finding F8). Scores are the mean over the runs, with the worst and best run.
- Single values are an exact match, ignoring case and spacing; `null` only matches `null`. `education` only has to agree on whether a degree is asked for, and which level (bachelor, master, PhD).
- Lists are micro-averaged: matches, misses and extras are summed over all cases. A language matches only with the same level and the same required flag.
- `all_skills` ignores which list a skill is in. Where it is higher than the two lists, skills were found but filed in the wrong list (finding F3).
- A failed extraction counts as wrong on every field. Errors by case leave failed runs out, so their counts are out of the runs that returned an answer.
- The labels follow eval/LABELLING.md. Cases are synthetic, drafted with Claude and reviewed by a person.
