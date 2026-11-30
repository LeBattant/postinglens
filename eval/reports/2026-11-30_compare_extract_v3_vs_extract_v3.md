# Comparison: `extract_v3` vs `extract_v3`

- **A:** `extract_v3` on `gpt-5-mini` (2026-11-30, 3 runs, commit `bdf6713`)
- **B:** `extract_v3` on `gpt-5-mini` (2026-11-30, 3 runs, commit `76a2830`)
- 40 cases, scored against the current gold labels.
- Cost: A $0.2457, B $0.2379 (238 and 235 API calls).

## Fields

| Field | Metric | A | B | Change | Verdict |
|---|---|---|---|---|---|
| `title` | accuracy | 1.00 | **1.00** | +0.00 | within the spread |
| `company` | accuracy | 0.99 | **1.00** | +0.01 | within the spread |
| `location` | accuracy | 0.97 | **0.98** | +0.01 | within the spread |
| `work_mode` | accuracy | 1.00 | **1.00** | +0.00 | within the spread |
| `seniority` | accuracy | 1.00 | **1.00** | +0.00 | within the spread |
| `years_of_experience` | accuracy | 1.00 | **1.00** | +0.00 | within the spread |
| `education` | accuracy | 0.97 | **1.00** | +0.03 | within the spread |
| `deadline` | accuracy | 0.97 | **1.00** | +0.03 | clear gain |
| `required_skills` | F1 | 0.90 | **0.90** | +0.01 | within the spread |
| `nice_to_have_skills` | F1 | 0.86 | **0.84** | -0.03 | within the spread |
| `all_skills` | F1 | 0.92 | **0.94** | +0.02 | clear gain |
| `languages` | F1 | 0.95 | **0.93** | -0.02 | within the spread |

## By kind of case

A → B, means over the runs.

| Kind | Cases | Single values | Required skills F1 | Nice-to-have F1 | Languages F1 |
|---|---|---|---|---|---|
| agency | 2 | 1.00 → 1.00 | 0.76 → 0.75 | 1.00 → 1.00 | 1.00 → 1.00 |
| baseline | 1 | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 |
| boilerplate | 3 | 0.99 → 1.00 | 0.87 → 0.96 | 1.00 → 0.79 | 1.00 → 1.00 |
| both-lists | 2 | 0.94 → 0.98 | 0.97 → 1.00 | 0.37 → 0.44 | 1.00 → 0.89 |
| deadline | 11 | 0.97 → 1.00 | 0.94 → 0.97 | 0.82 → 0.91 | 0.89 → 0.86 |
| education | 12 | 0.99 → 1.00 | 0.87 → 0.87 | 0.94 → 0.87 | 0.97 → 0.90 |
| granularity | 5 | 1.00 → 1.00 | 0.95 → 0.92 | 0.85 → 0.72 | 0.89 → 0.96 |
| hybrid | 20 | 0.99 → 1.00 | 0.91 → 0.92 | 0.92 → 0.86 | 1.00 → 0.97 |
| injection | 3 | 0.96 → 1.00 | 0.85 → 0.95 | 0.47 → 1.00 | 0.86 → 1.00 |
| location-format | 11 | 0.99 → 1.00 | 0.88 → 0.90 | 0.87 → 0.85 | 0.93 → 0.90 |
| non-english | 4 | 0.98 → 1.00 | 0.96 → 0.96 | 1.00 → 1.00 | 0.96 → 0.92 |
| onsite | 10 | 0.99 → 1.00 | 0.88 → 0.86 | 0.87 → 0.79 | 0.91 → 0.88 |
| optional-language | 10 | 0.98 → 1.00 | 0.90 → 0.91 | 0.89 → 0.86 | 0.99 → 0.95 |
| prose | 4 | 0.99 → 1.00 | 0.96 → 0.99 | 1.00 → 0.92 | 1.00 → 1.00 |
| qualifiers | 6 | 1.00 → 1.00 | 0.82 → 0.84 | 1.00 → 1.00 | 1.00 → 1.00 |
| remote | 7 | 0.97 → 0.99 | 0.86 → 0.91 | 0.68 → 0.83 | 0.80 → 0.88 |
| seniority-word | 8 | 0.99 → 1.00 | 0.96 → 0.94 | 0.99 → 0.82 | 0.88 → 0.79 |
| sparse | 2 | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 |
| x-or-y | 15 | 1.00 → 1.00 | 0.90 → 0.88 | 0.88 → 0.82 | 0.96 → 0.95 |

## Cases that changed

| Case | Wrong fields A | Wrong fields B |
|---|---|---|
| 008 Prompt injection with real requirements after the attack | 12 | 0 |
| 016 Prompt injection in an HTML comment, remote within one country | 4 | 0 |
| 012 Azure services with a gender marker in the title | 8 | 5 |
| 024 'Staff' in the title, remote in Europe, deadline without a year | 6 | 3 |
| 004 SRE with an AWS platform and its services | 2 | 0 |
| 010 Requirements in prose, inside long boilerplate | 3 | 1 |
| 038 Several optional languages, and Python named twice | 6 | 4 |
| 005 Junior Java role in German | 3 | 2 |
| 028 Boilerplate with technology from the company's history, no work mode | 1 | 0 |
| 031 QA automation, a tool named as required and as a plus | 4 | 3 |
| 033 Data scientist with three optional languages | 4 | 3 |
| 011 Google Cloud platform with its services, and 'Terraform or Pulumi' | 0 | 6 |
| 025 Internship for students, with 'Python or Java' | 1 | 6 |
| 018 'One of Java, Kotlin or Scala' and 'such as Kafka or RabbitMQ' | 2 | 5 |
| 003 Data engineer with two 'X or Y' choices and 'Medior' | 0 | 2 |
| 017 Remote with no region, and 'AWS or GCP' | 0 | 2 |
| 019 Slash alternatives, GKE, and a language that is not required | 4 | 6 |
| 002 Remote frontend role with an 'X or Y' testing tool | 4 | 5 |
| 020 Azure data role described in prose, with two optional languages | 0 | 1 |
| 022 'Lead' in the title, two cities, and qualifiers on React | 0 | 1 |
| 023 'Principal' with a preferred PhD, inside long boilerplate | 2 | 3 |
| 035 Embedded software in a lab, with C and C++ | 4 | 5 |

11 better, 11 worse, 18 unchanged.

## How to read this

- Scores are means over the runs (accuracy for single values, F1 for lists).
- **Clear gain / loss:** every run of B is above (or below) every run of A. Otherwise the change is within the run-to-run spread, and more runs would be needed to call it.
- Cases: wrong fields summed over all runs (a field wrong in 3 runs counts 3).
