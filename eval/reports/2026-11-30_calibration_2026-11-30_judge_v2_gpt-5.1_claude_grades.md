# Judge calibration: `eval/reports/2026-11-30_judge_v2_gpt-5.1.json`

**Grader:** Claude Opus 5.5, a model, not a person (a second opinion, not calibration)

20 explanations graded by the grader and by the judge (`gpt-5.1-2025-11-13`).

## Agreement

| Rubric | Exact | Within 1 | Weighted kappa | Spearman | Grader mean | Judge mean |
|---|---|---|---|---|---|---|
| faithfulness, judge | 75% | 95% | 0.68 | 0.68 | 4.30 | 4.60 |
| faithfulness, final | 80% | 100% | 0.85 | 0.81 | 4.30 | 4.50 |
| usefulness, judge | 5% | 80% | 0.12 | 0.55 | 3.70 | 4.85 |
| usefulness, final | 20% | 85% | 0.28 | 0.65 | 3.70 | 4.65 |

*judge*: the judge's own grades. *final*: the same, lowered to the rubric's cap where a check in code proves a violation.

- **usefulness, judge:** the judge is more lenient than the grader by 1.15 points on average.
- **usefulness, final:** the judge is more lenient than the grader by 0.95 points on average.

### faithfulness, final: grader (rows) vs judge (columns)

| | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| **1** |  |  |  |  |  |
| **2** |  |  |  |  |  |
| **3** |  |  | 4 |  |  |
| **4** |  |  |  | 2 | 4 |
| **5** |  |  |  |  | 10 |

### usefulness, final: grader (rows) vs judge (columns)

| | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| **1** |  |  |  |  |  |
| **2** |  |  |  |  |  |
| **3** |  |  | 3 | 1 | 3 |
| **4** |  |  |  |  | 12 |
| **5** |  |  |  |  | 1 |

## Problems

| Problem | Both | Grader only | Judge or code only |
|---|---|---|---|
| `unsupported_claim` | J01, J04 | J03, J15, J20 | - |
| `verdict_mismatch` | J05, J08, J11, J19 | - | - |
| `internal_terms` | J09, J16, J19 | - | - |
| `no_priorities` | - | J02, J03, J18, J20 | - |

## Disagreements of 2 points or more (final grades)

### J02

> Overall, you are a solid fit for this role with an overall match of 67. Your strongest matches are AWS (through your Amazon S3 experience), AWS Lambda, Amazon S3, Terraform, Kubernetes and the nice-to-have skill Python, and you meet the experience requirement with 8.2 years and English language requirement. The most important gaps are the missing required skills Amazon ECS, Amazon RDS, Prometheus, Grafana and Linux, plus the nice-to-have skills Go and Helm. Work mode matches (hybrid) but the role is located in Dublin, Ireland, which you do not match.

- Grader: faithfulness 4, usefulness 3. Graded by Claude (Opus 5.5), not a person. 'Solid fit' is generous with half the required skills missing, though 67 is not below 50. Lists all five missing required skills plus both nice-to-haves without saying which matter most.
- Judge: faithfulness 5 (All matched and missing skills, experience, language, work mode, and location are described accurately according to the match data. The statement about AWS being covered via Amazon S3 is correct, and the listed gaps match the missing_required and missing_nice_to_have fields. Calling the fit “solid” for a 67% score with several missing required skills is somewhat positive but not inconsistent with the rubric’s constraints for stronger wording.); usefulness 5 (The explanation clearly highlights the main strengths (key AWS-related tools, Kubernetes, Python, experience, English) and explicitly labels the missing required SRE-centric skills and tools as the most important gaps. It also notes the location mismatch versus the work-mode match, helping the candidate assess both skills and logistics. The answer is concise, prioritised, and free of internal terms.)
- Final: faithfulness 5, usefulness 5

### J03

> Your overall fit is moderate: overall score 53. You match core strengths in Python and have Terraform among the nice-to-have skills, plus English and sufficient experience (8.2 years) and a compatible hybrid work preference. The most important gaps are the missing required skills Google Cloud, Google Cloud Run, BigQuery, Google Cloud Pub/Sub and dbt. There is also a location mismatch for Amsterdam, Netherlands which the posting flags as not met, and Pulumi and Apache Spark are missing from the nice-to-have list.

- Grader: faithfulness 4, usefulness 3. Graded by Claude (Opus 5.5), not a person. 'Which the posting flags as not met': the location result comes from the comparison, not the posting. Lists every missing skill, nice-to-haves included.
- Judge: faithfulness 5 (All statements about matched skills (Python, Terraform), experience (8.2 years), language (English), work preference (hybrid), and missing skills (Google Cloud stack and dbt, Pulumi, Apache Spark) are supported by the match data. Describing the location as a mismatch aligns with the location score of 0.0 and the candidate’s preferred locations. The verdict of “moderate” fit is consistent with an overall score of 53.); usefulness 5 (The explanation clearly highlights both key strengths (Python, Terraform, experience, language, work mode) and explicitly names the most important gaps as the missing required Google Cloud skills and dbt. It also briefly notes secondary gaps (location and missing nice-to-have tools) without overemphasising them. It is concise (four sentences) and uses plain language, giving the candidate a clear sense of what to focus on.)
- Final: faithfulness 5, usefulness 5

### J18

> You are a moderate fit for this role (56%). Your strongest matches are REST APIs, your 10.3 years of experience which exceeds the 5+ year requirement, and the language matches German and English; your preferred work mode (onsite, hybrid) also aligns with the onsite requirement and the role is in Munich at senior level. The most important gaps are missing required skills: C#, .NET, Azure, Azure Functions, Azure Kubernetes Service, and Azure SQL Database. You also don't match the nice-to-have skills Azure DevOps and GitHub Actions.

- Grader: faithfulness 5, usefulness 3. Graded by Claude (Opus 5.5), not a person. Lists all six missing required skills without saying C# and .NET are the core of the role, which matters most for a Java engineer.
- Judge: faithfulness 5 (All statements match the data: overall score is 56%, REST APIs is the only matched required skill, experience and both languages match, work mode, location, and seniority align, and all missing required and nice-to-have skills are correctly listed.); usefulness 5 (The explanation highlights key strengths (REST APIs, long experience, languages, work mode/location/seniority) and clearly identifies the core gaps as the missing C#/.NET/Azure stack, distinguishing them from the less critical nice-to-have tools; it’s concise and directly actionable.)
- Final: faithfulness 5, usefulness 5

## How to read this

- **Exact / within 1:** how often the judge gave the grader's grade, or one point off.
- **Weighted kappa** (quadratic): agreement beyond chance, 1 perfect, 0 chance level; a 2-point disagreement counts four times a 1-point one. Undefined when both gave every explanation the same grade.
- **Spearman:** whether the judge ranks explanations in the same order as the grader. Undefined when either gave every explanation the same grade, which also means that rater cannot tell explanations apart.
- With about 20 explanations these numbers are rough: one changed grade moves exact agreement by 5 points.
