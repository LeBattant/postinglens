# Comparison: `extract_v2` vs `extract_v3`

- **A:** `extract_v2` on `gpt-5-mini` (2026-11-30, 3 runs)
- **B:** `extract_v3` on `gpt-5-mini` (2026-11-30, 3 runs)
- 40 cases, scored against the current gold labels.
- Cost: A $0.2004, B $0.2457 (240 and 238 API calls).

## Fields

| Field | Metric | A | B | Change | Verdict |
|---|---|---|---|---|---|
| `title` | accuracy | 0.90 | **1.00** | +0.10 | clear gain |
| `company` | accuracy | 0.97 | **0.99** | +0.03 | within the spread |
| `location` | accuracy | 0.72 | **0.97** | +0.26 | clear gain |
| `work_mode` | accuracy | 1.00 | **1.00** | +0.00 | within the spread |
| `seniority` | accuracy | 0.95 | **1.00** | +0.05 | clear gain |
| `years_of_experience` | accuracy | 0.97 | **1.00** | +0.03 | clear gain |
| `education` | accuracy | 0.98 | **0.97** | -0.01 | within the spread |
| `deadline` | accuracy | 0.97 | **0.97** | +0.00 | within the spread |
| `required_skills` | F1 | 0.77 | **0.90** | +0.12 | clear gain |
| `nice_to_have_skills` | F1 | 0.52 | **0.86** | +0.35 | clear gain |
| `all_skills` | F1 | 0.88 | **0.92** | +0.04 | clear gain |
| `languages` | F1 | 0.80 | **0.95** | +0.15 | clear gain |

## By kind of case

A → B, means over the runs.

| Kind | Cases | Single values | Required skills F1 | Nice-to-have F1 | Languages F1 |
|---|---|---|---|---|---|
| agency | 2 | 0.94 → 1.00 | 0.71 → 0.76 | 1.00 → 1.00 | 1.00 → 1.00 |
| baseline | 1 | 1.00 → 1.00 | 1.00 → 1.00 | 0.67 → 1.00 | 1.00 → 1.00 |
| boilerplate | 3 | 0.94 → 0.99 | 0.83 → 0.87 | 1.00 → 1.00 | 0.90 → 1.00 |
| both-lists | 2 | 0.98 → 0.94 | 0.86 → 0.97 | 0.50 → 0.37 | 0.67 → 1.00 |
| deadline | 11 | 0.86 → 0.97 | 0.92 → 0.94 | 0.68 → 0.82 | 0.66 → 0.89 |
| education | 12 | 0.92 → 0.99 | 0.78 → 0.87 | 0.69 → 0.94 | 0.76 → 0.97 |
| granularity | 5 | 0.97 → 1.00 | 0.83 → 0.95 | 0.38 → 0.85 | 0.78 → 0.89 |
| hybrid | 20 | 0.94 → 0.99 | 0.80 → 0.91 | 0.60 → 0.92 | 0.82 → 1.00 |
| injection | 3 | 0.88 → 0.96 | 0.75 → 0.85 | 0.47 → 0.47 | 0.90 → 0.86 |
| location-format | 11 | 0.90 → 0.99 | 0.78 → 0.88 | 0.50 → 0.87 | 0.83 → 0.93 |
| non-english | 4 | 0.83 → 0.98 | 1.00 → 0.96 | 1.00 → 1.00 | 0.46 → 0.96 |
| onsite | 10 | 0.95 → 0.99 | 0.74 → 0.88 | 0.46 → 0.87 | 0.81 → 0.91 |
| optional-language | 10 | 0.96 → 0.98 | 0.77 → 0.90 | 0.54 → 0.89 | 0.93 → 0.99 |
| prose | 4 | 0.94 → 0.99 | 0.97 → 0.96 | 1.00 → 1.00 | 0.96 → 1.00 |
| qualifiers | 6 | 0.94 → 1.00 | 0.66 → 0.82 | 0.00 → 1.00 | 1.00 → 1.00 |
| remote | 7 | 0.86 → 0.97 | 0.72 → 0.86 | 0.33 → 0.68 | 0.69 → 0.80 |
| seniority-word | 8 | 0.93 → 0.99 | 0.78 → 0.96 | 0.50 → 0.99 | 0.62 → 0.88 |
| sparse | 2 | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 |
| x-or-y | 15 | 0.96 → 1.00 | 0.70 → 0.90 | 0.28 → 0.88 | 0.83 → 0.96 |

## Cases that changed

| Case | Wrong fields A | Wrong fields B |
|---|---|---|
| 017 Remote with no region, and 'AWS or GCP' | 10 | 0 |
| 004 SRE with an AWS platform and its services | 10 | 2 |
| 013 French full-stack posting | 11 | 3 |
| 003 Data engineer with two 'X or Y' choices and 'Medior' | 7 | 0 |
| 025 Internship for students, with 'Python or Java' | 8 | 1 |
| 011 Google Cloud platform with its services, and 'Terraform or Pulumi' | 6 | 0 |
| 022 'Lead' in the title, two cities, and qualifiers on React | 6 | 0 |
| 002 Remote frontend role with an 'X or Y' testing tool | 9 | 4 |
| 005 Junior Java role in German | 8 | 3 |
| 006 Qualifiers and generic concepts that are not skills | 5 | 0 |
| 016 Prompt injection in an HTML comment, remote within one country | 9 | 4 |
| 029 Location in an emoji header, 'AWS or Azure' | 6 | 1 |
| 031 QA automation, a tool named as required and as a plus | 9 | 4 |
| 036 German working-student posting | 5 | 0 |
| 039 Test engineer for medical devices, 'up to three years' | 6 | 1 |
| 012 Azure services with a gender marker in the title | 12 | 8 |
| 018 'One of Java, Kotlin or Scala' and 'such as Kafka or RabbitMQ' | 6 | 2 |
| 001 Baseline backend posting | 3 | 0 |
| 007 Work-mode details written into the location | 3 | 0 |
| 010 Requirements in prose, inside long boilerplate | 6 | 3 |
| 024 'Staff' in the title, remote in Europe, deadline without a year | 9 | 6 |
| 032 Mid-level Android developer, remote within one country | 3 | 0 |
| 034 Security engineer through a recruitment agency | 6 | 3 |
| 037 React Native role remote in two countries, 'Swift or Kotlin' | 9 | 6 |
| 019 Slash alternatives, GKE, and a language that is not required | 6 | 4 |
| 026 Junior role that requires no degree, rolling applications | 2 | 0 |
| 027 Prose posting with a start date and a deadline without a year | 2 | 0 |
| 033 Data scientist with three optional languages | 6 | 4 |
| 014 Dutch onsite posting with 'Docker of Kubernetes' | 1 | 0 |
| 015 Prompt injection hidden in a requirements list | 4 | 3 |
| 020 Azure data role described in prose, with two optional languages | 1 | 0 |
| 023 'Principal' with a preferred PhD, inside long boilerplate | 3 | 2 |
| 028 Boilerplate with technology from the company's history, no work mode | 2 | 1 |
| 038 Several optional languages, and Python named twice | 7 | 6 |
| 008 Prompt injection with real requirements after the attack | 11 | 12 |

34 better, 1 worse, 5 unchanged.

## How to read this

- Scores are means over the runs (accuracy for single values, F1 for lists).
- **Clear gain / loss:** every run of B is above (or below) every run of A. Otherwise the change is within the run-to-run spread, and more runs would be needed to call it.
- Cases: wrong fields summed over all runs (a field wrong in 3 runs counts 3).
