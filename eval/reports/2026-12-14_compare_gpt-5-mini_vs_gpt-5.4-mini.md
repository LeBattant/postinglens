# Comparison: `extract_v3` vs `extract_v3`

- **A:** `extract_v3` on `gpt-5-mini` (2026-11-30, 3 runs, commit `76a2830`)
- **B:** `extract_v3` on `gpt-5.4-mini` (2026-12-14, 3 runs, commit `7a9bf31` with uncommitted changes)
- 40 cases, scored against the current gold labels.
- Cost: A $0.2379, B $0.4425 (235 and 234 API calls).

## Fields

| Field | Metric | A | B | Change | Verdict |
|---|---|---|---|---|---|
| `title` | accuracy | 1.00 | **0.95** | -0.05 | clear loss |
| `company` | accuracy | 1.00 | **1.00** | +0.00 | within the spread |
| `location` | accuracy | 0.98 | **0.97** | -0.02 | within the spread |
| `work_mode` | accuracy | 1.00 | **1.00** | +0.00 | within the spread |
| `seniority` | accuracy | 1.00 | **1.00** | +0.00 | within the spread |
| `years_of_experience` | accuracy | 1.00 | **0.99** | -0.01 | within the spread |
| `education` | accuracy | 1.00 | **0.97** | -0.03 | within the spread |
| `deadline` | accuracy | 1.00 | **1.00** | +0.00 | within the spread |
| `required_skills` | F1 | 0.91 | **0.90** | -0.01 | within the spread |
| `nice_to_have_skills` | F1 | 0.84 | **0.78** | -0.06 | clear loss |
| `all_skills` | F1 | 0.94 | **0.95** | +0.01 | clear gain |
| `languages` | F1 | 0.93 | **0.92** | -0.01 | within the spread |

## By kind of case

A → B, means over the runs.

| Kind | Cases | Single values | Required skills F1 | Nice-to-have F1 | Languages F1 |
|---|---|---|---|---|---|
| agency | 2 | 1.00 → 1.00 | 0.75 → 0.78 | 1.00 → 1.00 | 1.00 → 1.00 |
| baseline | 1 | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 |
| boilerplate | 3 | 1.00 → 1.00 | 0.96 → 0.98 | 0.79 → 1.00 | 1.00 → 1.00 |
| both-lists | 2 | 0.98 → 0.94 | 1.00 → 0.95 | 0.44 → 0.78 | 0.89 → 1.00 |
| deadline | 11 | 1.00 → 0.98 | 0.97 → 0.95 | 0.91 → 0.84 | 0.86 → 0.90 |
| education | 12 | 1.00 → 0.98 | 0.87 → 0.91 | 0.87 → 0.90 | 0.90 → 0.95 |
| granularity | 5 | 1.00 → 1.00 | 0.92 → 0.87 | 0.72 → 0.44 | 0.96 → 0.73 |
| hybrid | 20 | 1.00 → 0.99 | 0.92 → 0.92 | 0.86 → 0.80 | 0.97 → 0.94 |
| injection | 3 | 1.00 → 1.00 | 1.00 → 0.89 | 1.00 → 0.83 | 1.00 → 1.00 |
| location-format | 11 | 1.00 → 0.98 | 0.91 → 0.89 | 0.85 → 0.75 | 0.90 → 0.93 |
| non-english | 4 | 1.00 → 0.96 | 0.96 → 0.99 | 1.00 → 1.00 | 0.92 → 0.92 |
| onsite | 10 | 1.00 → 0.98 | 0.86 → 0.85 | 0.79 → 0.75 | 0.88 → 0.93 |
| optional-language | 10 | 1.00 → 0.98 | 0.91 → 0.92 | 0.86 → 0.86 | 0.95 → 0.99 |
| prose | 4 | 1.00 → 1.00 | 0.99 → 0.99 | 0.92 → 0.75 | 1.00 → 0.96 |
| qualifiers | 6 | 1.00 → 1.00 | 0.84 → 0.86 | 1.00 → 0.56 | 1.00 → 0.94 |
| remote | 7 | 0.99 → 0.98 | 0.91 → 0.87 | 0.83 → 0.75 | 0.88 → 0.79 |
| seniority-word | 8 | 1.00 → 0.98 | 0.94 → 0.90 | 0.82 → 0.85 | 0.79 → 0.83 |
| sparse | 2 | 1.00 → 0.98 | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 |
| x-or-y | 15 | 1.00 → 0.99 | 0.88 → 0.85 | 0.82 → 0.72 | 0.95 → 0.89 |

## Cases that changed

| Case | Wrong fields A | Wrong fields B |
|---|---|---|
| 023 'Principal' with a preferred PhD, inside long boilerplate | 3 | 0 |
| 011 Google Cloud platform with its services, and 'Terraform or Pulumi' | 6 | 4 |
| 018 'One of Java, Kotlin or Scala' and 'such as Kafka or RabbitMQ' | 5 | 3 |
| 003 Data engineer with two 'X or Y' choices and 'Medior' | 2 | 1 |
| 013 French full-stack posting | 3 | 2 |
| 021 Qualifiers and generic concepts next to named tools | 3 | 2 |
| 029 Location in an emoji header, 'AWS or Azure' | 1 | 0 |
| 035 Embedded software in a lab, with C and C++ | 5 | 4 |
| 038 Several optional languages, and Python named twice | 4 | 3 |
| 004 SRE with an AWS platform and its services | 0 | 9 |
| 032 Mid-level Android developer, remote within one country | 0 | 5 |
| 016 Prompt injection in an HTML comment, remote within one country | 0 | 4 |
| 012 Azure services with a gender marker in the title | 5 | 8 |
| 020 Azure data role described in prose, with two optional languages | 1 | 4 |
| 022 'Lead' in the title, two cities, and qualifiers on React | 1 | 4 |
| 006 Qualifiers and generic concepts that are not skills | 0 | 2 |
| 015 Prompt injection hidden in a requirements list | 0 | 2 |
| 030 Machine learning role with qualifiers on LLMs and generic data terms | 3 | 5 |
| 036 German working-student posting | 0 | 2 |
| 039 Test engineer for medical devices, 'up to three years' | 1 | 3 |
| 005 Junior Java role in German | 2 | 3 |
| 009 Sparse posting: nothing may be invented | 0 | 1 |
| 019 Slash alternatives, GKE, and a language that is not required | 6 | 7 |
| 037 React Native role remote in two countries, 'Swift or Kotlin' | 6 | 7 |

9 better, 15 worse, 16 unchanged.

## How to read this

- Scores are means over the runs (accuracy for single values, F1 for lists).
- **Clear gain / loss:** every run of B is above (or below) every run of A. Otherwise the change is within the run-to-run spread, and more runs would be needed to call it.
- Cases: wrong fields summed over all runs (a field wrong in 3 runs counts 3).
