# Comparison: `extract_v3` vs `extract_v4`

- **A:** `extract_v3` on `gpt-5.4-mini` (2026-12-14, 3 runs, commit `7a9bf31` with uncommitted changes)
- **B:** `extract_v4` on `gpt-5.4-mini` (2026-12-15, 3 runs, commit `e24c847` with uncommitted changes)
- 40 cases, scored against the current gold labels.
- Cost: A $0.4425, B $0.2662 (234 and 230 API calls).

## Fields

| Field | Metric | A | B | Change | Verdict |
|---|---|---|---|---|---|
| `title` | accuracy | 0.95 | **1.00** | +0.05 | clear gain |
| `company` | accuracy | 1.00 | **0.99** | -0.01 | within the spread |
| `location` | accuracy | 0.97 | **0.97** | +0.00 | within the spread |
| `work_mode` | accuracy | 1.00 | **1.00** | +0.00 | within the spread |
| `seniority` | accuracy | 1.00 | **0.99** | -0.01 | within the spread |
| `years_of_experience` | accuracy | 0.99 | **0.99** | +0.00 | within the spread |
| `education` | accuracy | 0.97 | **0.97** | +0.00 | within the spread |
| `deadline` | accuracy | 1.00 | **0.99** | -0.01 | within the spread |
| `required_skills` | F1 | 0.90 | **0.96** | +0.06 | clear gain |
| `nice_to_have_skills` | F1 | 0.78 | **0.94** | +0.16 | clear gain |
| `all_skills` | F1 | 0.95 | **0.98** | +0.03 | clear gain |
| `languages` | F1 | 0.92 | **0.95** | +0.03 | within the spread |

## By kind of case

A → B, means over the runs.

| Kind | Cases | Single values | Required skills F1 | Nice-to-have F1 | Languages F1 |
|---|---|---|---|---|---|
| agency | 2 | 1.00 → 1.00 | 0.78 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 |
| baseline | 1 | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 |
| boilerplate | 3 | 1.00 → 0.99 | 0.98 → 0.97 | 1.00 → 1.00 | 1.00 → 1.00 |
| both-lists | 2 | 0.94 → 0.94 | 0.95 → 1.00 | 0.78 → 0.89 | 1.00 → 0.94 |
| deadline | 11 | 0.98 → 0.98 | 0.95 → 0.97 | 0.84 → 0.94 | 0.90 → 0.92 |
| education | 12 | 0.98 → 0.98 | 0.91 → 0.94 | 0.90 → 0.94 | 0.95 → 0.94 |
| granularity | 5 | 1.00 → 1.00 | 0.87 → 0.93 | 0.44 → 0.85 | 0.73 → 0.85 |
| hybrid | 20 | 0.99 → 0.99 | 0.92 → 0.97 | 0.80 → 0.97 | 0.94 → 0.91 |
| injection | 3 | 1.00 → 1.00 | 0.89 → 0.94 | 0.83 → 0.92 | 1.00 → 1.00 |
| location-format | 11 | 0.98 → 1.00 | 0.89 → 0.97 | 0.75 → 0.95 | 0.93 → 0.90 |
| non-english | 4 | 0.96 → 0.97 | 0.99 → 0.98 | 1.00 → 0.93 | 0.92 → 0.83 |
| onsite | 10 | 0.98 → 0.98 | 0.85 → 0.92 | 0.75 → 0.88 | 0.93 → 1.00 |
| optional-language | 10 | 0.98 → 0.98 | 0.92 → 0.93 | 0.86 → 0.96 | 0.99 → 0.97 |
| prose | 4 | 1.00 → 1.00 | 0.99 → 0.96 | 0.75 → 1.00 | 0.96 → 0.93 |
| qualifiers | 6 | 1.00 → 1.00 | 0.86 → 0.98 | 0.56 → 1.00 | 0.94 → 1.00 |
| remote | 7 | 0.98 → 0.98 | 0.87 → 0.95 | 0.75 → 0.94 | 0.79 → 1.00 |
| seniority-word | 8 | 0.98 → 0.99 | 0.90 → 0.98 | 0.85 → 0.99 | 0.83 → 1.00 |
| sparse | 2 | 0.98 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 |
| x-or-y | 15 | 0.99 → 0.99 | 0.85 → 0.94 | 0.72 → 0.92 | 0.89 → 0.97 |

## Cases that changed

| Case | Wrong fields A | Wrong fields B |
|---|---|---|
| 012 Azure services with a gender marker in the title | 8 | 2 |
| 025 Internship for students, with 'Python or Java' | 6 | 0 |
| 004 SRE with an AWS platform and its services | 9 | 4 |
| 037 React Native role remote in two countries, 'Swift or Kotlin' | 7 | 2 |
| 011 Google Cloud platform with its services, and 'Terraform or Pulumi' | 4 | 0 |
| 022 'Lead' in the title, two cities, and qualifiers on React | 4 | 0 |
| 032 Mid-level Android developer, remote within one country | 5 | 1 |
| 002 Remote frontend role with an 'X or Y' testing tool | 5 | 2 |
| 030 Machine learning role with qualifiers on LLMs and generic data terms | 5 | 2 |
| 034 Security engineer through a recruitment agency | 3 | 0 |
| 039 Test engineer for medical devices, 'up to three years' | 3 | 0 |
| 006 Qualifiers and generic concepts that are not skills | 2 | 0 |
| 016 Prompt injection in an HTML comment, remote within one country | 4 | 2 |
| 017 Remote with no region, and 'AWS or GCP' | 2 | 0 |
| 024 'Staff' in the title, remote in Europe, deadline without a year | 3 | 1 |
| 003 Data engineer with two 'X or Y' choices and 'Medior' | 1 | 0 |
| 009 Sparse posting: nothing may be invented | 1 | 0 |
| 018 'One of Java, Kotlin or Scala' and 'such as Kafka or RabbitMQ' | 3 | 2 |
| 019 Slash alternatives, GKE, and a language that is not required | 7 | 6 |
| 021 Qualifiers and generic concepts next to named tools | 2 | 1 |
| 031 QA automation, a tool named as required and as a plus | 3 | 2 |
| 035 Embedded software in a lab, with C and C++ | 4 | 3 |
| 005 Junior Java role in German | 3 | 5 |
| 033 Data scientist with three optional languages | 3 | 5 |
| 010 Requirements in prose, inside long boilerplate | 1 | 2 |
| 023 'Principal' with a preferred PhD, inside long boilerplate | 0 | 1 |

22 better, 4 worse, 14 unchanged.

## How to read this

- Scores are means over the runs (accuracy for single values, F1 for lists).
- **Clear gain / loss:** every run of B is above (or below) every run of A. Otherwise the change is within the run-to-run spread, and more runs would be needed to call it.
- Cases: wrong fields summed over all runs (a field wrong in 3 runs counts 3).
