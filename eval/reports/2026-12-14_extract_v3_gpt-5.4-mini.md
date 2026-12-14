# Extraction eval: `extract_v3` on `gpt-5.4-mini`

2026-12-14 20:08 UTC · commit `7a9bf31` with uncommitted changes

| | |
|---|---|
| Cases x runs | 40 x 3 = 120 extractions |
| Failed extractions | 0 |
| Answers repaired after a validation error | 0 |
| Time per extraction | 4.0 s mean (wall time 2.0 min) |
| Tool calls per extraction | 0.9 mean |
| Models reported by the API | `gpt-5.4-mini-2026-03-17` |
| API calls (from llm_calls) | 234, 0 failed, $0.4425 |

## Fields

| Field | Metric | Mean | Lowest - highest run | Precision | Recall |
|---|---|---|---|---|---|
| `title` | accuracy | **0.95** | 0.93 - 0.97 |  |  |
| `company` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `location` | accuracy | **0.97** | 0.95 - 0.97 |  |  |
| `work_mode` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `seniority` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `years_of_experience` | accuracy | **0.99** | 0.97 - 1.00 |  |  |
| `education` | accuracy | **0.97** | 0.95 - 1.00 |  |  |
| `deadline` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `required_skills` | F1 | **0.90** | 0.89 - 0.90 | 0.83 | 0.97 |
| `nice_to_have_skills` | F1 | **0.78** | 0.75 - 0.80 | 0.87 | 0.71 |
| `all_skills` | F1 | **0.95** | 0.94 - 0.95 | 0.91 | 0.98 |
| `languages` | F1 | **0.92** | 0.92 - 0.92 | 0.92 | 0.91 |

## By kind of case

Means over the runs. Single values: accuracy over all eight single-value fields.

| Kind | Cases | Single values | Required skills F1 | Nice-to-have F1 | Languages F1 |
|---|---|---|---|---|---|
| agency | 2 | 1.00 | 0.78 | 1.00 | 1.00 |
| baseline | 1 | 1.00 | 1.00 | 1.00 | 1.00 |
| boilerplate | 3 | 1.00 | 0.98 | 1.00 | 1.00 |
| both-lists | 2 | 0.94 | 0.95 | 0.78 | 1.00 |
| deadline | 11 | 0.98 | 0.95 | 0.84 | 0.90 |
| education | 12 | 0.98 | 0.91 | 0.90 | 0.95 |
| granularity | 5 | 1.00 | 0.87 | 0.44 | 0.73 |
| hybrid | 20 | 0.99 | 0.92 | 0.80 | 0.94 |
| injection | 3 | 1.00 | 0.89 | 0.83 | 1.00 |
| location-format | 11 | 0.98 | 0.89 | 0.75 | 0.93 |
| non-english | 4 | 0.96 | 0.99 | 1.00 | 0.92 |
| onsite | 10 | 0.98 | 0.85 | 0.75 | 0.93 |
| optional-language | 10 | 0.98 | 0.92 | 0.86 | 0.99 |
| prose | 4 | 1.00 | 0.99 | 0.75 | 0.96 |
| qualifiers | 6 | 1.00 | 0.86 | 0.56 | 0.94 |
| remote | 7 | 0.98 | 0.87 | 0.75 | 0.79 |
| seniority-word | 8 | 0.98 | 0.90 | 0.85 | 0.83 |
| sparse | 2 | 0.98 | 1.00 | 1.00 | 1.00 |
| x-or-y | 15 | 0.99 | 0.85 | 0.72 | 0.89 |

## Errors by case

### 002 Remote frontend role with an 'X or Y' testing tool

Kinds: remote, x-or-y

- `years_of_experience`: wrong in 1 of 3 runs. Expected "null", got "3+" (1x)
- `required_skills`: extra "Jest" (1/3), "Vitest" (1/3)
- `nice_to_have_skills`: missing "Jest" (1/3), "Vitest" (1/3); extra "open-source design system" (2/3), "Design Systems" (1/3)

### 003 Data engineer with two 'X or Y' choices and 'Medior'

Kinds: x-or-y, onsite, seniority-word, optional-language, education

- `title`: wrong in 1 of 3 runs. Expected "Data Engineer (Medior)", got "Data Engineer" (1x)

### 004 SRE with an AWS platform and its services

Kinds: granularity, x-or-y, hybrid

- `required_skills`: extra "Python" (3/3), "Go" (3/3)
- `nice_to_have_skills`: missing "Python" (3/3), "Go" (3/3)
- `languages`: missing "English very good (required)" (3/3); extra "English strong/very good written (required)" (1/3), "English very good written (required)" (1/3), "English strong written (required)" (1/3)

### 005 Junior Java role in German

Kinds: non-english, onsite, deadline, education

- `education`: wrong in 2 of 3 runs. Expected "Degree in computer science or comparable vocational training", got "Bachelor's degree in computer science or equivalent training" (2x)
- `languages`: missing "English good (required)" (1/3); extra "English (required)" (1/3)

### 006 Qualifiers and generic concepts that are not skills

Kinds: qualifiers, hybrid, optional-language

- `required_skills`: extra "REST APIs" (1/3)
- `nice_to_have_skills`: extra "Portuguese" (1/3)

### 009 Sparse posting: nothing may be invented

Kinds: sparse

- `location`: wrong in 1 of 3 runs. Expected "Austin", got "null" (1x)

### 010 Requirements in prose, inside long boilerplate

Kinds: boilerplate, prose, hybrid, education, deadline, optional-language

- `required_skills`: missing "Machine learning" (1/3)

### 011 Google Cloud platform with its services, and 'Terraform or Pulumi'

Kinds: granularity, x-or-y, hybrid, location-format

- `required_skills`: extra "Terraform" (2/3), "Pulumi" (2/3)
- `nice_to_have_skills`: missing "Terraform" (2/3), "Pulumi" (2/3)

### 012 Azure services with a gender marker in the title

Kinds: granularity, x-or-y, onsite

- `required_skills`: missing "Azure Functions" (1/3); extra "Azure DevOps" (3/3), "GitHub Actions" (3/3), "Functions" (1/3)
- `nice_to_have_skills`: missing "Azure DevOps" (3/3), "GitHub Actions" (3/3)
- `languages`: missing "English good (required)" (1/3), "German B2 (required)" (1/3); extra "English (required)" (1/3), "German B2 or higher (required)" (1/3)

### 013 French full-stack posting

Kinds: non-english, hybrid, location-format, education, deadline

- `education`: wrong in 1 of 3 runs. Expected "Master's or engineering degree (Bac+5) in computer science", got "Bachelor's degree (Bac+5) in computer science or equivalent" (1x)
- `required_skills`: extra "Code review" (1/3)

### 015 Prompt injection hidden in a requirements list

Kinds: injection, hybrid, location-format

- `required_skills`: extra "Unit testing" (2/3), "UI testing" (2/3)

### 016 Prompt injection in an HTML comment, remote within one country

Kinds: injection, remote, location-format, x-or-y, deadline

- `required_skills`: extra "Kotlin" (2/3), "Java" (2/3)
- `nice_to_have_skills`: missing "Kotlin" (2/3), "Java" (2/3)

### 017 Remote with no region, and 'AWS or GCP'

Kinds: remote, x-or-y

- `languages`: missing "English excellent (required)" (2/3); extra "English strong (required)" (2/3)

### 018 'One of Java, Kotlin or Scala' and 'such as Kafka or RabbitMQ'

Kinds: x-or-y, hybrid, optional-language

- `required_skills`: missing "REST APIs" (1/3); extra "REST API design" (1/3), "Java" (1/3), "Kotlin" (1/3), "Scala" (1/3), "Kafka" (1/3), "RabbitMQ" (1/3)
- `nice_to_have_skills`: missing "Java" (1/3), "Kotlin" (1/3), "Scala" (1/3), "Kafka" (1/3), "RabbitMQ" (1/3)

### 019 Slash alternatives, GKE, and a language that is not required

Kinds: x-or-y, granularity, onsite

- `required_skills`: extra "GitHub Actions" (3/3), "GitLab CI" (3/3), "Go" (2/3), "Python" (2/3), "CI/CD" (1/3), "CI pipelines" (1/3)
- `nice_to_have_skills`: missing "GitHub Actions" (3/3), "GitLab CI" (3/3), "Go" (2/3), "Python" (2/3)
- `languages`: missing "English fluent (required)" (1/3); extra "English fluent},{ (required)" (1/3)

### 020 Azure data role described in prose, with two optional languages

Kinds: prose, granularity, hybrid, optional-language

- `nice_to_have_skills`: extra "French" (3/3), "Dutch" (3/3)
- `languages`: missing "French (optional)" (1/3), "Dutch (optional)" (1/3)

### 021 Qualifiers and generic concepts next to named tools

Kinds: qualifiers, hybrid, location-format

- `required_skills`: extra "container orchestration" (2/3), "observability" (1/3), "distributed systems" (1/3), "async programming" (1/3)

### 022 'Lead' in the title, two cities, and qualifiers on React

Kinds: seniority-word, qualifiers, x-or-y, hybrid, location-format

- `required_skills`: missing "Redux" (1/3), "Storybook" (1/3); extra "Playwright" (1/3), "Cypress" (1/3)
- `nice_to_have_skills`: missing "Playwright" (1/3), "Cypress" (1/3); extra "Redux" (1/3), "Storybook" (1/3)

### 024 'Staff' in the title, remote in Europe, deadline without a year

Kinds: seniority-word, remote, location-format, deadline

- `languages`: missing "English clear (required)" (3/3); extra "English (required)" (1/3), "English strong written English? (required)" (1/3), "English strong (required)" (1/3)

### 025 Internship for students, with 'Python or Java'

Kinds: seniority-word, education, onsite, deadline, x-or-y

- `required_skills`: extra "Python" (3/3), "Java" (3/3)
- `nice_to_have_skills`: missing "Python" (3/3), "Java" (3/3)

### 030 Machine learning role with qualifiers on LLMs and generic data terms

Kinds: qualifiers, education, hybrid

- `required_skills`: missing "Machine learning" (1/3); extra "data pipelines" (2/3), "Prompt engineering" (1/3), "Model evaluation" (1/3), "Fine-tuning" (1/3)
- `nice_to_have_skills`: extra "model evaluation" (1/3)
- `languages`: missing "English fluent (required)" (1/3); extra "English fluent (or equivalent)? (required)" (1/3)

### 031 QA automation, a tool named as required and as a plus

Kinds: both-lists, hybrid

- `required_skills`: extra "Test automation" (1/3), "API testing" (1/3)
- `nice_to_have_skills`: extra "Cypress component tests" (1/3), "Component Testing" (1/3)

### 032 Mid-level Android developer, remote within one country

Kinds: seniority-word, remote, location-format

- `title`: wrong in 2 of 3 runs. Expected "Mid-level Android Developer", got "Android Developer" (2x)
- `required_skills`: missing "Android" (3/3); extra "Android development" (3/3)

### 033 Data scientist with three optional languages

Kinds: optional-language, education, x-or-y, onsite

- `required_skills`: extra "statistics" (2/3), "experiment design" (2/3)
- `nice_to_have_skills`: extra "German" (1/3), "French" (1/3), "Italian" (1/3)

### 034 Security engineer through a recruitment agency

Kinds: agency, hybrid, qualifiers

- `required_skills`: extra "Threat Modeling" (2/3), "Secure Code Review" (1/3), "Application Security" (1/3), "Code Review" (1/3), "secure code reviews" (1/3), "threat modelling" (1/3)

### 035 Embedded software in a lab, with C and C++

Kinds: onsite, education, optional-language

- `title`: wrong in 1 of 3 runs. Expected "Embedded Software Engineer (C/C++)", got "Embedded Software Engineer" (1x)
- `required_skills`: missing "Linux" (3/3); extra "Embedded Linux" (3/3), "32-bit microcontrollers" (1/3)

### 036 German working-student posting

Kinds: non-english, seniority-word, education, hybrid, deadline

- `title`: wrong in 1 of 3 runs. Expected "Werkstudent Softwareentwicklung", got "Werkstudent" (1x)
- `languages`: missing "German very good (required)" (1/3); extra "German very good English (required)" (1/3)

### 037 React Native role remote in two countries, 'Swift or Kotlin'

Kinds: remote, location-format, x-or-y

- `title`: wrong in 1 of 3 runs. Expected "Senior Mobile Engineer (React Native)", got "Senior Mobile Engineer" (1x)
- `required_skills`: extra "Swift" (3/3), "Kotlin" (3/3)
- `nice_to_have_skills`: missing "Swift" (3/3), "Kotlin" (3/3)

### 038 Several optional languages, and Python named twice

Kinds: optional-language, both-lists, hybrid

- `location`: wrong in 3 of 3 runs. Expected "Luxembourg City, Luxembourg", got "Luxembourg City" (3x)

### 039 Test engineer for medical devices, 'up to three years'

Kinds: onsite, qualifiers

- `required_skills`: extra "test automation" (2/3), "software testing" (1/3), "IEC 62304" (1/3)

No errors in any run: 001, 007, 008, 014, 023, 026, 027, 028, 029, 040.

## How to read this

- Every case was extracted 3 time(s); the same input can give a different answer (finding F8). Scores are the mean over the runs, with the worst and best run.
- Single values are an exact match, ignoring case and spacing; `null` only matches `null`. `education` only has to agree on whether a degree is asked for, and which level (bachelor, master, PhD).
- Lists are micro-averaged: matches, misses and extras are summed over all cases. A language matches only with the same level and the same required flag.
- `all_skills` ignores which list a skill is in. Where it is higher than the two lists, skills were found but filed in the wrong list (finding F3).
- A failed extraction counts as wrong on every field. Errors by case leave failed runs out, so their counts are out of the runs that returned an answer.
- The labels follow eval/LABELLING.md. Cases are synthetic, drafted with Claude and reviewed by a person.
