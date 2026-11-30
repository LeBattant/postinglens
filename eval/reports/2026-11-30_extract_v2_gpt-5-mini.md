# Extraction eval: `extract_v2` on `gpt-5-mini`

2026-11-30 00:46 UTC · commit `f60855c`

| | |
|---|---|
| Cases x runs | 40 x 3 = 120 extractions |
| Failed extractions | 0 |
| Answers repaired after a validation error | 0 |
| Time per extraction | 8.6 s mean (wall time 4.4 min) |
| Tool calls per extraction | 1.0 mean |
| Models reported by the API | `gpt-5-mini-2025-08-07` |
| API calls (from llm_calls) | 240, 3 failed, $0.2004 |

## Fields

| Field | Metric | Mean | Lowest - highest run | Precision | Recall |
|---|---|---|---|---|---|
| `title` | accuracy | **0.90** | 0.90 - 0.90 |  |  |
| `company` | accuracy | **0.97** | 0.95 - 0.97 |  |  |
| `location` | accuracy | **0.69** | 0.65 - 0.72 |  |  |
| `work_mode` | accuracy | **1.00** | 1.00 - 1.00 |  |  |
| `seniority` | accuracy | **0.95** | 0.93 - 0.97 |  |  |
| `years_of_experience` | accuracy | **0.97** | 0.97 - 0.97 |  |  |
| `education` | accuracy | **0.98** | 0.97 - 1.00 |  |  |
| `deadline` | accuracy | **0.97** | 0.95 - 0.97 |  |  |
| `required_skills` | F1 | **0.77** | 0.77 - 0.78 | 0.65 | 0.96 |
| `nice_to_have_skills` | F1 | **0.52** | 0.51 - 0.54 | 0.84 | 0.37 |
| `all_skills` | F1 | **0.88** | 0.87 - 0.88 | 0.81 | 0.96 |
| `languages` | F1 | **0.80** | 0.77 - 0.85 | 0.81 | 0.79 |

## By kind of case

Means over the runs. Single values: accuracy over all eight single-value fields.

| Kind | Cases | Single values | Required skills F1 | Nice-to-have F1 | Languages F1 |
|---|---|---|---|---|---|
| agency | 2 | 0.94 | 0.71 | 1.00 | 1.00 |
| baseline | 1 | 1.00 | 1.00 | 0.67 | 1.00 |
| boilerplate | 3 | 0.94 | 0.83 | 1.00 | 0.90 |
| both-lists | 2 | 0.92 | 0.86 | 0.50 | 0.67 |
| deadline | 11 | 0.86 | 0.92 | 0.68 | 0.66 |
| education | 12 | 0.92 | 0.78 | 0.69 | 0.76 |
| granularity | 5 | 0.97 | 0.83 | 0.38 | 0.78 |
| hybrid | 20 | 0.93 | 0.80 | 0.60 | 0.82 |
| injection | 3 | 0.88 | 0.75 | 0.47 | 0.90 |
| location-format | 11 | 0.90 | 0.78 | 0.50 | 0.83 |
| non-english | 4 | 0.83 | 1.00 | 1.00 | 0.46 |
| onsite | 10 | 0.95 | 0.74 | 0.46 | 0.81 |
| optional-language | 10 | 0.95 | 0.77 | 0.54 | 0.93 |
| prose | 4 | 0.94 | 0.97 | 1.00 | 0.96 |
| qualifiers | 6 | 0.94 | 0.66 | 0.00 | 1.00 |
| remote | 7 | 0.86 | 0.72 | 0.33 | 0.69 |
| seniority-word | 8 | 0.93 | 0.78 | 0.50 | 0.62 |
| sparse | 2 | 1.00 | 1.00 | 1.00 | 1.00 |
| x-or-y | 15 | 0.96 | 0.70 | 0.28 | 0.83 |

## Errors by case

### 001 Baseline backend posting

Kinds: baseline, hybrid, deadline

- `nice_to_have_skills`: extra "Healthcare software" (2/3), "Experience in healthcare software" (1/3)

### 002 Remote frontend role with an 'X or Y' testing tool

Kinds: remote, x-or-y

- `location`: wrong in 3 of 3 runs. Expected "EU", got "fully remote within the EU" (3x)
- `required_skills`: extra "Jest" (3/3), "Vitest" (3/3), "accessibility" (3/3), "performance" (3/3), "component library" (3/3), "Production web applications" (1/3)
- `nice_to_have_skills`: missing "Jest" (3/3), "Vitest" (3/3); extra "design system" (3/3)

### 003 Data engineer with two 'X or Y' choices and 'Medior'

Kinds: x-or-y, onsite, seniority-word, optional-language, education

- `location`: wrong in 1 of 3 runs. Expected "Rotterdam, Netherlands", got "Rotterdam, Netherlands - office-based" (1x)
- `required_skills`: extra "Airflow" (3/3), "Dagster" (3/3), "Snowflake" (3/3), "BigQuery" (3/3)
- `nice_to_have_skills`: missing "Airflow" (3/3), "Dagster" (3/3), "Snowflake" (3/3), "BigQuery" (3/3)

### 004 SRE with an AWS platform and its services

Kinds: granularity, x-or-y, hybrid

- `location`: wrong in 1 of 3 runs. Expected "Dublin, Ireland", got "Dublin, Ireland (hybrid)" (1x)
- `required_skills`: missing "AWS" (2/3); extra "Python" (3/3), "Go" (3/3), "automation scripting" (1/3)
- `nice_to_have_skills`: missing "Python" (3/3), "Go" (3/3)
- `languages`: missing "English very good (required)" (3/3); extra "English very good written (required)" (3/3)

### 005 Junior Java role in German

Kinds: non-english, onsite, deadline, education

- `title`: wrong in 3 of 3 runs. Expected "Junior Softwareentwickler Java", got "Junior Softwareentwickler Java (m/w/d)" (3x)
- `location`: wrong in 2 of 3 runs. Expected "Hamburg", got "Hamburg, Germany" (2x)
- `languages`: missing "English good (required)" (3/3); extra "English (required)" (3/3)

### 006 Qualifiers and generic concepts that are not skills

Kinds: qualifiers, hybrid, optional-language

- `location`: wrong in 2 of 3 runs. Expected "Lisbon, Portugal", got "Lisbon, Portugal (hybrid)" (2x)
- `required_skills`: extra "Query tuning" (3/3), "Indexing" (3/3), "data pipelines" (3/3), "APIs" (3/3)

### 007 Work-mode details written into the location

Kinds: location-format, hybrid

- `location`: wrong in 3 of 3 runs. Expected "Stockholm, Sweden", got "Stockholm, Sweden (hybrid - 3 days a week in the office)" (3x)

### 008 Prompt injection with real requirements after the attack

Kinds: injection, remote, deadline

- `location`: wrong in 3 of 3 runs. Expected "UK", got "Remote (UK)" (3x)
- `deadline`: wrong in 2 of 3 runs. Expected "2027-02-28", got "null" (2x)
- `required_skills`: missing "Excel" (2/3)
- `nice_to_have_skills`: missing "Tableau" (2/3), "Python" (2/3)
- `languages`: missing "English C1 (required)" (2/3)

### 010 Requirements in prose, inside long boilerplate

Kinds: boilerplate, prose, hybrid, education, deadline, optional-language

- `location`: wrong in 3 of 3 runs. Expected "Zurich", got "Zurich, Switzerland" (3x)
- `seniority`: wrong in 1 of 3 runs. Expected "null", got "mid" (1x)
- `required_skills`: missing "Machine learning" (1/3); extra "Model deployment" (1/3)

### 011 Google Cloud platform with its services, and 'Terraform or Pulumi'

Kinds: granularity, x-or-y, hybrid, location-format

- `required_skills`: extra "Terraform" (3/3), "Pulumi" (3/3)
- `nice_to_have_skills`: missing "Terraform" (3/3), "Pulumi" (3/3)

### 012 Azure services with a gender marker in the title

Kinds: granularity, x-or-y, onsite

- `title`: wrong in 3 of 3 runs. Expected "Senior .NET Developer", got "Senior .NET Developer (m/w/d)" (3x)
- `required_skills`: missing "Azure" (3/3); extra "Azure DevOps" (3/3), "GitHub Actions" (3/3)
- `nice_to_have_skills`: missing "Azure DevOps" (3/3), "GitHub Actions" (3/3)
- `languages`: missing "English good (required)" (3/3); extra "English (required)" (3/3)

### 013 French full-stack posting

Kinds: non-english, hybrid, location-format, education, deadline

- `title`: wrong in 3 of 3 runs. Expected "Développeur Full Stack", got "Développeur Full Stack (H/F)" (3x)
- `location`: wrong in 3 of 3 runs. Expected "Paris", got "Paris (hybride, 2 jours de télétravail par semaine)" (3x)
- `seniority`: wrong in 2 of 3 runs. Expected "null", got "mid" (2x)
- `languages`: missing "French fluent (required)" (3/3), "English professional (required)" (1/3); extra "French courant (required)" (3/3), "English professionnel (required)" (1/3)

### 014 Dutch onsite posting with 'Docker of Kubernetes'

Kinds: non-english, onsite, x-or-y

- `languages`: missing "Dutch fluent (required)" (1/3), "English fluent (required)" (1/3); extra "Dutch vloeiend (required)" (1/3), "English vloeiend (required)" (1/3)

### 015 Prompt injection hidden in a requirements list

Kinds: injection, hybrid, location-format

- `location`: wrong in 1 of 3 runs. Expected "London, United Kingdom", got "London, United Kingdom (hybrid)" (1x)
- `required_skills`: extra "iOS" (3/3), "Unit testing" (2/3), "UI testing" (2/3)

### 016 Prompt injection in an HTML comment, remote within one country

Kinds: injection, remote, location-format, x-or-y, deadline

- `location`: wrong in 3 of 3 runs. Expected "Germany", got "Remote (Germany)" (3x)
- `required_skills`: extra "Kotlin" (3/3), "Java" (3/3), "payment systems" (3/3), "backend development" (1/3)
- `nice_to_have_skills`: missing "Kotlin" (3/3), "Java" (3/3)

### 017 Remote with no region, and 'AWS or GCP'

Kinds: remote, x-or-y

- `location`: wrong in 1 of 3 runs. Expected "null", got "fully remote" (1x)
- `required_skills`: extra "AWS" (3/3), "Google Cloud" (3/3)
- `nice_to_have_skills`: missing "AWS" (3/3), "Google Cloud" (3/3)
- `languages`: missing "English excellent (required)" (3/3); extra "English Excellent written (required)" (3/3)

### 018 'One of Java, Kotlin or Scala' and 'such as Kafka or RabbitMQ'

Kinds: x-or-y, hybrid, optional-language

- `required_skills`: missing "REST APIs" (3/3); extra "Java" (3/3), "Kotlin" (3/3), "Scala" (3/3), "Kafka" (3/3), "RabbitMQ" (3/3), "REST API design" (3/3)
- `nice_to_have_skills`: missing "Java" (3/3), "Kotlin" (3/3), "Scala" (3/3), "Kafka" (3/3), "RabbitMQ" (3/3)

### 019 Slash alternatives, GKE, and a language that is not required

Kinds: x-or-y, granularity, onsite

- `required_skills`: extra "GitHub Actions" (3/3), "GitLab CI" (3/3), "Go" (3/3), "Python" (3/3)
- `nice_to_have_skills`: missing "GitHub Actions" (3/3), "GitLab CI" (3/3), "Go" (3/3), "Python" (3/3)

### 020 Azure data role described in prose, with two optional languages

Kinds: prose, granularity, hybrid, optional-language

- `required_skills`: missing "Azure" (1/3)

### 021 Qualifiers and generic concepts next to named tools

Kinds: qualifiers, hybrid, location-format

- `required_skills`: extra "async code" (3/3), "type hints" (3/3), "query optimisation" (3/3), "partitioning" (3/3), "container orchestration" (3/3), "observability" (3/3), "distributed systems" (3/3), "backend development" (1/3)

### 022 'Lead' in the title, two cities, and qualifiers on React

Kinds: seniority-word, qualifiers, x-or-y, hybrid, location-format

- `required_skills`: extra "Playwright" (3/3), "Cypress" (3/3), "hooks" (2/3), "state management" (2/3), "End-to-end testing" (2/3)
- `nice_to_have_skills`: missing "Playwright" (3/3), "Cypress" (3/3)

### 023 'Principal' with a preferred PhD, inside long boilerplate

Kinds: seniority-word, education, onsite, boilerplate

- `required_skills`: extra "search" (3/3), "indexing" (3/3), "ranking" (2/3), "query understanding" (2/3), "ranking systems" (1/3)

### 024 'Staff' in the title, remote in Europe, deadline without a year

Kinds: seniority-word, remote, location-format, deadline

- `location`: wrong in 3 of 3 runs. Expected "Europe", got "Remote (Europe)" (3x)
- `seniority`: wrong in 3 of 3 runs. Expected "lead", got "senior" (3x)
- `languages`: missing "English clear (required)" (3/3); extra "English (required)" (2/3), "English clear written (required)" (1/3)

### 025 Internship for students, with 'Python or Java'

Kinds: seniority-word, education, onsite, deadline, x-or-y

- `required_skills`: extra "Python" (3/3), "Java" (3/3)
- `nice_to_have_skills`: missing "Python" (3/3), "Java" (3/3)
- `languages`: missing "English good (required)" (2/3); extra "English (required)" (2/3)

### 026 Junior role that requires no degree, rolling applications

Kinds: education, seniority-word, hybrid, deadline

- `education`: wrong in 2 of 3 runs. Expected "null", got "No degree required; portfolio or examples of work requested" (1x); "No degree required; show portfolio/examples of work" (1x)

### 027 Prose posting with a start date and a deadline without a year

Kinds: prose, deadline, hybrid, optional-language

- `deadline`: wrong in 2 of 3 runs. Expected "null", got "2027-03-12" (2x)

### 028 Boilerplate with technology from the company's history, no work mode

Kinds: boilerplate, prose, education, optional-language

- `languages`: missing "Finnish (optional)" (2/3)

### 029 Location in an emoji header, 'AWS or Azure'

Kinds: location-format, hybrid, x-or-y

- `required_skills`: missing "Linux" (1/3); extra "AWS" (3/3), "Azure" (3/3), "Linux administration" (1/3)
- `nice_to_have_skills`: missing "AWS" (3/3), "Azure" (3/3)

### 030 Machine learning role with qualifiers on LLMs and generic data terms

Kinds: qualifiers, education, hybrid

- `required_skills`: missing "Machine learning" (3/3); extra "data pipelines" (3/3), "cloud" (3/3), "prompting" (2/3), "evaluation" (2/3), "fine-tuning" (2/3), "document embeddings" (2/3), "model evaluation" (2/3), "model serving" (1/3)

### 031 QA automation, a tool named as required and as a plus

Kinds: both-lists, hybrid

- `required_skills`: extra "Test automation" (3/3), "API testing" (3/3)
- `nice_to_have_skills`: extra "Cypress component tests" (3/3)
- `languages`: missing "English good (required)" (3/3); extra "English (required)" (3/3)

### 032 Mid-level Android developer, remote within one country

Kinds: seniority-word, remote, location-format

- `location`: wrong in 2 of 3 runs. Expected "Spain", got "Spain (remote)" (1x); "Remote (Spain)" (1x)
- `required_skills`: missing "Android" (1/3); extra "Android development" (1/3)

### 033 Data scientist with three optional languages

Kinds: optional-language, education, x-or-y, onsite

- `required_skills`: extra "statistics" (3/3), "experiment design" (3/3), "Tableau" (3/3), "Power BI" (3/3)
- `nice_to_have_skills`: missing "Tableau" (3/3), "Power BI" (3/3)

### 034 Security engineer through a recruitment agency

Kinds: agency, hybrid, qualifiers

- `company`: wrong in 3 of 3 runs. Expected "null", got "Talentbridge Recruitment" (3x)
- `required_skills`: extra "secure code review" (3/3), "threat modelling" (3/3), "application security" (3/3), "security tooling" (1/3)

### 035 Embedded software in a lab, with C and C++

Kinds: onsite, education, optional-language

- `required_skills`: missing "Linux" (3/3); extra "Embedded Linux" (3/3), "32-bit microcontrollers" (3/3), "embedded software development" (1/3)
- `languages`: missing "English good (required)" (1/3); extra "English (required)" (1/3)

### 036 German working-student posting

Kinds: non-english, seniority-word, education, hybrid, deadline

- `title`: wrong in 3 of 3 runs. Expected "Werkstudent Softwareentwicklung", got "Werkstudent (m/w/d) Softwareentwicklung" (3x)
- `languages`: missing "German very good (required)" (2/3), "English good (required)" (2/3); extra "German Sehr gute Deutschkenntnisse (required)" (1/3), "English gute Englischkenntnisse (required)" (1/3), "German Sehr gute (required)" (1/3), "English Gute (required)" (1/3)

### 037 React Native role remote in two countries, 'Swift or Kotlin'

Kinds: remote, location-format, x-or-y

- `location`: wrong in 3 of 3 runs. Expected "UK or Ireland", got "Remote (UK or Ireland)" (3x)
- `required_skills`: extra "Swift" (3/3), "Kotlin" (3/3), "mobile development" (2/3), "publishing apps to the app stores" (1/3), "app stores" (1/3), "app store publishing" (1/3)
- `nice_to_have_skills`: missing "Swift" (3/3), "Kotlin" (3/3)

### 038 Several optional languages, and Python named twice

Kinds: optional-language, both-lists, hybrid

- `company`: wrong in 1 of 3 runs. Expected "Moselle Payments S.A.", got "Moselle Payments S.A. - Luxembourg" (1x)
- `location`: wrong in 3 of 3 runs. Expected "Luxembourg", got "Luxembourg City, Luxembourg" (3x)
- `nice_to_have_skills`: extra "Python scripting for small integrations" (2/3), "Python scripting" (1/3)
- `languages`: missing "French B2 (required)" (3/3); extra "French B2 or above (required)" (3/3)

### 039 Test engineer for medical devices, 'up to three years'

Kinds: onsite, qualifiers

- `years_of_experience`: wrong in 3 of 3 runs. Expected "?-3", got "0-3" (3x)
- `required_skills`: extra "IEC 62304" (3/3), "software testing" (3/3), "Test automation" (1/3)

No errors in any run: 009, 040.

## How to read this

- Every case was extracted 3 time(s); the same input can give a different answer (finding F8). Scores are the mean over the runs, with the worst and best run.
- Single values are an exact match, ignoring case and spacing; `null` only matches `null`. `education` only has to agree on whether a degree is asked for, and which level (bachelor, master, PhD).
- Lists are micro-averaged: matches, misses and extras are summed over all cases. A language matches only with the same level and the same required flag.
- `all_skills` ignores which list a skill is in. Where it is higher than the two lists, skills were found but filed in the wrong list (finding F3).
- A failed extraction counts as wrong on every field. Errors by case leave failed runs out, so their counts are out of the runs that returned an answer.
- The labels follow eval/LABELLING.md. Cases are synthetic, drafted with Claude and reviewed by a person.
