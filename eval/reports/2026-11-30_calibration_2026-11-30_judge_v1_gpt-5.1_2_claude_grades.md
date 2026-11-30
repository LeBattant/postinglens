# Judge calibration: `eval/reports/2026-11-30_judge_v1_gpt-5.1_2.json`

**Grader:** Claude Opus 5.5, a model, not a person (a second opinion, not calibration)

20 explanations graded by the grader and by the judge (`gpt-5.1-2025-11-13`).

## Agreement

| Rubric | Exact | Within 1 | Weighted kappa | Spearman | Grader mean | Judge mean |
|---|---|---|---|---|---|---|
| faithfulness, judge | 70% | 100% | 0.78 | 0.76 | 4.30 | 4.60 |
| faithfulness, final | 70% | 100% | 0.78 | 0.76 | 4.30 | 4.60 |
| usefulness, judge | 5% | 65% | 0.00 | undefined | 3.70 | 5.00 |
| usefulness, final | 20% | 80% | 0.23 | 0.55 | 3.70 | 4.70 |

*judge*: the judge's own grades. *final*: the same, lowered to the rubric's cap where a check in code proves a violation.

- **usefulness, judge:** the judge gave every explanation a 5, so it cannot tell good explanations from weak ones on this rubric.
- **usefulness, judge:** the judge is more lenient than the grader by 1.30 points on average.
- **usefulness, final:** the judge is more lenient than the grader by 1.00 points on average.

### faithfulness, final: grader (rows) vs judge (columns)

| | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| **1** |  |  |  |  |  |
| **2** |  |  |  |  |  |
| **3** |  |  | 4 |  |  |
| **4** |  |  |  |  | 6 |
| **5** |  |  |  |  | 10 |

### usefulness, final: grader (rows) vs judge (columns)

| | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| **1** |  |  |  |  |  |
| **2** |  |  |  |  |  |
| **3** |  |  | 3 |  | 4 |
| **4** |  |  |  |  | 12 |
| **5** |  |  |  |  | 1 |

## Problems

| Problem | Both | Grader only | Judge or code only |
|---|---|---|---|
| `unsupported_claim` | - | J01, J03, J04, J15, J20 | - |
| `verdict_mismatch` | J05, J08, J11, J19 | - | - |
| `internal_terms` | J09, J16, J19 | - | - |
| `no_priorities` | - | J02, J03, J18, J20 | - |

## Disagreements of 2 points or more (final grades)

### J02

> Overall, you are a solid fit for this role with an overall match of 67. Your strongest matches are AWS (through your Amazon S3 experience), AWS Lambda, Amazon S3, Terraform, Kubernetes and the nice-to-have skill Python, and you meet the experience requirement with 8.2 years and English language requirement. The most important gaps are the missing required skills Amazon ECS, Amazon RDS, Prometheus, Grafana and Linux, plus the nice-to-have skills Go and Helm. Work mode matches (hybrid) but the role is located in Dublin, Ireland, which you do not match.

- Grader: faithfulness 4, usefulness 3. Graded by Claude (Opus 5.5), not a person. 'Solid fit' is generous with half the required skills missing, though 67 is not below 50. Lists all five missing required skills plus both nice-to-haves without saying which matter most.
- Judge: faithfulness 5 (All mentioned matched and missing skills and languages correspond exactly to the match data, including AWS via Amazon S3 and the listed gaps. The overall characterization as a solid fit is consistent with an overall score of 67 and no missing language or experience requirements. The work mode and location comments are supported by the match block, since work mode matches and preferred locations exclude Dublin.); usefulness 5 (The explanation clearly highlights key strengths (core matched skills, Python, experience, and English) and then prioritizes the most important gaps by naming the missing required skills before the nice-to-haves. It also briefly notes the work mode and location situation, helping the candidate judge practical fit. It is concise (4 sentences) and actionable about what to emphasize and what to improve.)
- Final: faithfulness 5, usefulness 5

### J03

> Your overall fit is moderate: overall score 53. You match core strengths in Python and have Terraform among the nice-to-have skills, plus English and sufficient experience (8.2 years) and a compatible hybrid work preference. The most important gaps are the missing required skills Google Cloud, Google Cloud Run, BigQuery, Google Cloud Pub/Sub and dbt. There is also a location mismatch for Amsterdam, Netherlands which the posting flags as not met, and Pulumi and Apache Spark are missing from the nice-to-have list.

- Grader: faithfulness 4, usefulness 3. Graded by Claude (Opus 5.5), not a person. 'Which the posting flags as not met': the location result comes from the comparison, not the posting. Lists every missing skill, nice-to-haves included.
- Judge: faithfulness 5 (All statements about matched skills (Python, Terraform), experience (8.2 years), language (English), work mode (hybrid), and gaps (Google Cloud stack, dbt, Pulumi, Apache Spark, Amsterdam location) are directly supported by the match data. The characterization of the overall fit as moderate aligns with an overall score of 53. No claims conflict with the match block.); usefulness 5 (The explanation clearly states the overall fit, highlights the key strengths (Python, Terraform, English, experience, hybrid preference), and explicitly prioritizes the most important gaps (missing Google Cloud-related required skills) before mentioning secondary gaps (location and nice-to-have tools). It is concise, in plain language, and gives the candidate a clear idea what to emphasize and what to improve.)
- Final: faithfulness 5, usefulness 5

### J18

> You are a moderate fit for this role (56%). Your strongest matches are REST APIs, your 10.3 years of experience which exceeds the 5+ year requirement, and the language matches German and English; your preferred work mode (onsite, hybrid) also aligns with the onsite requirement and the role is in Munich at senior level. The most important gaps are missing required skills: C#, .NET, Azure, Azure Functions, Azure Kubernetes Service, and Azure SQL Database. You also don't match the nice-to-have skills Azure DevOps and GitHub Actions.

- Grader: faithfulness 5, usefulness 3. Graded by Claude (Opus 5.5), not a person. Lists all six missing required skills without saying C# and .NET are the core of the role, which matters most for a Java engineer.
- Judge: faithfulness 5 (All statements about matched skills (REST APIs), experience, languages, work mode, location, and seniority are supported by the match data. The explanation correctly identifies all missing required and nice-to-have skills. Calling the fit "moderate" for a 56% score with several missing required skills is appropriate and consistent with the data.); usefulness 5 (The explanation is concise (four sentences) and clearly highlights the key strengths and the most important gaps, prioritising missing required skills over nice-to-haves. It uses plain language and gives the candidate a clear sense of what to emphasise (experience, REST APIs, languages, location) and what they would need to learn (C#, .NET, Azure stack and related tools). This makes it straightforward for the candidate to decide and act.)
- Final: faithfulness 5, usefulness 5

### J20

> Your overall fit for this role is 60%. Your strongest matches are Python, fluent English, 6.5 years of experience (exceeding the 5+ year requirement), and alignment with the hybrid work mode and Utrecht location. The most important gaps are Machine learning, PyTorch, LLMs, FastAPI, and pgvector, which are listed as missing. The posting-level seniority is senior and your profile partially matches that requirement.

- Grader: faithfulness 4, usefulness 3. Graded by Claude (Opus 5.5), not a person. 'Fluent English' is not in the match block. Lists five missing skills without saying that Machine learning, PyTorch and LLMs are the heart of the role; 'listed as missing' and 'posting-level seniority' sound like the system.
- Judge: faithfulness 5 (All statements align with the match data: 60% overall score, Python as the only matched required skill, English, experience, work mode, and location all match, the missing skills list is correct, and the seniority is correctly described as partially matched. Nothing contradicts the provided scores or lists.); usefulness 5 (The explanation clearly names the main strengths (Python, language, experience, work mode, location) and the most important gaps (all missing required skills) in a few concise sentences. It also mentions the partial seniority match, helping the candidate understand how they compare to the senior expectation, so it is actionable and well-prioritized.)
- Final: faithfulness 5, usefulness 5

## How to read this

- **Exact / within 1:** how often the judge gave the grader's grade, or one point off.
- **Weighted kappa** (quadratic): agreement beyond chance, 1 perfect, 0 chance level; a 2-point disagreement counts four times a 1-point one. Undefined when both gave every explanation the same grade.
- **Spearman:** whether the judge ranks explanations in the same order as the grader. Undefined when either gave every explanation the same grade, which also means that rater cannot tell explanations apart.
- With about 20 explanations these numbers are rough: one changed grade moves exact agreement by 5 points.
