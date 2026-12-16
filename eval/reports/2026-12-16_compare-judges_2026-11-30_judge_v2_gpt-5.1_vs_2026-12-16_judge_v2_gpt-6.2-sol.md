# Judges compared: `gpt-5.1` vs `gpt-6.2-sol`

- **A:** `gpt-5.1` with `judge_v2` (2026-11-30)
- **B:** `gpt-6.2-sol` with `judge_v2` (2026-12-16)
- The same 20 explanations, graded by both. The grades are the judges' own, before the checks in code (ADR-020), which apply to both alike.

## Agreement

| Rubric | Exact | Within 1 | Weighted kappa | Spearman | A mean | B mean |
|---|---|---|---|---|---|---|
| faithfulness | 70% | 90% | 0.56 | 0.60 | 4.60 | 4.20 |
| usefulness | 0% | 80% | 0.11 | 0.57 | 4.85 | 3.65 |

## Grades given

| Rubric | Judge | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| faithfulness | A | 0 | 0 | 3 | 2 | 15 |
| faithfulness | B | 0 | 0 | 5 | 6 | 9 |
| usefulness | A | 0 | 0 | 0 | 3 | 17 |
| usefulness | B | 0 | 0 | 7 | 13 | 0 |

## Problems named

| Problem | Both | A only | B only |
|---|---|---|---|
| `unsupported_claim` | J01, J04 | - | J03, J15, J17 |
| `verdict_mismatch` | J05, J11, J19 | - | J08 |
| `internal_terms` | J09, J19 | - | J16 |
| `no_priorities` | - | - | J02, J03, J06, J18, J20 |

## Different grades

### J01 (overall 100)

> You are an excellent fit for Backend Engineer (Python) at Fernwood Health with an overall match of 100. Your strongest matches are Python, FastAPI, PostgreSQL, Redis, Docker, and GitHub Actions, plus the nice-to-have Kubernetes; your profile also shows 8.2 years of experience (above the 3+ year requirement), fluent English, hybrid work preference, and Berlin location. There are no missing required or nice-to-have skills and no missing languages. Given this alignment, your background appears to meet the role’s technical, language, and work-mode expectations.

- **A, usefulness 5:** The explanation clearly conveys that the candidate is an excellent fit with no gaps and highlights the key strengths to emphasize (core tech stack, Kubernetes, experience, language, work mode, and location) in a concise way. It is 4 sentences, uses plain language, and gives the candidate a clear positive decision signal.
- **B, usefulness 4:** It identifies the required technical skills and makes clear there are no gaps to address. The final sentence repeats the verdict instead of highlighting concrete evidence to emphasize, such as running a booking API that handled two million requests a day.

### J02 (overall 67)

> Overall, you are a solid fit for this role with an overall match of 67. Your strongest matches are AWS (through your Amazon S3 experience), AWS Lambda, Amazon S3, Terraform, Kubernetes and the nice-to-have skill Python, and you meet the experience requirement with 8.2 years and English language requirement. The most important gaps are the missing required skills Amazon ECS, Amazon RDS, Prometheus, Grafana and Linux, plus the nice-to-have skills Go and Helm. Work mode matches (hybrid) but the role is located in Dublin, Ireland, which you do not match.

- **A, usefulness 5:** The explanation clearly highlights the main strengths (key AWS-related tools, Kubernetes, Python, experience, English) and explicitly labels the missing required SRE-centric skills and tools as the most important gaps. It also notes the location mismatch versus the work-mode match, helping the candidate assess both skills and logistics. The answer is concise, prioritised, and free of internal terms.
- **B, usefulness 3:** The explanation distinguishes required skills from optional ones, but lists all five required gaps without explaining which matter most for the SRE role. It also groups Go and Helm with the most important gaps even though they are optional.

### J03 (overall 53)

> Your overall fit is moderate: overall score 53. You match core strengths in Python and have Terraform among the nice-to-have skills, plus English and sufficient experience (8.2 years) and a compatible hybrid work preference. The most important gaps are the missing required skills Google Cloud, Google Cloud Run, BigQuery, Google Cloud Pub/Sub and dbt. There is also a location mismatch for Amsterdam, Netherlands which the posting flags as not met, and Pulumi and Apache Spark are missing from the nice-to-have list.

- **A, faithfulness 5:** All statements about matched skills (Python, Terraform), experience (8.2 years), language (English), work preference (hybrid), and missing skills (Google Cloud stack and dbt, Pulumi, Apache Spark) are supported by the match data. Describing the location as a mismatch aligns with the location score of 0.0 and the candidate’s preferred locations. The verdict of “moderate” fit is consistent with an overall score of 53.
- **B, faithfulness 4:** The moderate verdict fits the score of 53, and the skill, language, experience, and hybrid-work matches are reported correctly. The location mismatch is supported, but it comes from comparing the posting with the candidate’s preferences; the posting itself does not flag it.
- **A, usefulness 5:** The explanation clearly highlights both key strengths (Python, Terraform, experience, language, work mode) and explicitly names the most important gaps as the missing required Google Cloud skills and dbt. It also briefly notes secondary gaps (location and missing nice-to-have tools) without overemphasising them. It is concise (four sentences) and uses plain language, giving the candidate a clear sense of what to focus on.
- **B, usefulness 3:** The explanation separates required gaps from optional ones and identifies Python and Terraform as strengths. But it lists all five required gaps without explaining which are most central to the role or where the candidate should focus first.

### J04 (overall 94)

> Overall you are a very strong fit for this Backend Engineer role (overall score 94). Your strongest matches are the required skills Python, PostgreSQL, Docker, Git and pytest, plus fluent English, and you exceed the experience requirement with 8.2 years. Your preferred work mode also aligns with the posting’s hybrid set-up (you list hybrid, remote). The main gap is location: the role is in Vienna, Austria, which does not match your stated location.

- **A, usefulness 5:** The explanation clearly highlights your main strengths (required skills, language, experience, work mode) and identifies the single key gap (location) as the main concern. It is concise, prioritised, and stays within 4 sentences, giving clear guidance on how well you fit overall.
- **B, usefulness 4:** The explanation highlights the required skills and experience and correctly prioritizes Vienna as the main practical issue. Saying “stated location” blurs the distinction between where the candidate lives and where they prefer to work.

### J05 (overall 76)

> You are a strong fit for this Python Developer role (overall 76). Your strongest matches are Python, Django, and PostgreSQL, and you also match the nice-to-have skills Docker and Kubernetes; your experience (8.2 years) clearly exceeds the requirement. The main gaps are language and location: you match English but are missing Dutch, and the role is onsite in Eindhoven while you want hybrid/remote. Those location and language mismatches are the most important factors to address before moving forward.

- **A, usefulness 5:** The explanation highlights the key strengths (core tech stack and experience) and clearly flags the two main gaps—Dutch fluency and onsite Eindhoven location—as the most important issues to resolve, in a short, clear way. This is concrete and actionable without extra fluff or internal terms.
- **B, usefulness 4:** It highlights the candidate’s technical strengths and prioritises missing Dutch and the onsite requirement. The final sentence repeats those priorities instead of explaining that fluent Dutch is required or suggesting what to clarify before applying.

### J06 (overall 89)

> Overall, you are a strong fit for this role (overall score: 89). Your strongest matches are React, TypeScript, and Next.js, and you meet the language requirement (English) and the remote work preference. Among the nice-to-have skills you match Jest, but Vitest and GraphQL are missing. Also note seniority was only a partial match to the senior level the posting requests.

- **A, usefulness 5:** The explanation clearly states the strong overall fit, highlights core strengths (required stack, English, remote fit), and points out the main gaps (Vitest, GraphQL, and partial seniority match) without unnecessary detail. It implicitly emphasizes that required skills and overall fit are solid while the missing items are secondary, which helps the candidate understand where they stand and what to work on. It is concise (4 sentences) and uses no internal terms.
- **B, usefulness 4:** It highlights the core technical strengths and distinguishes optional skills from requirements. But it treats seniority as an afterthought rather than explaining why the senior level may matter more than the missing optional skills.

### J07 (overall 43)

> Your overall fit for this Lead Frontend Engineer role is 43%. Your strongest matches are React and TypeScript, which are both listed as matched. The most important gaps are the required skills Redux and Storybook, and the nice-to-have tools Playwright and Cypress are also missing; additionally your experience (2.2 years) is well below the 7+ years requested. Work mode aligns (hybrid), but seniority does not match the lead level, which further reduces the fit.

- **A, usefulness 5:** The explanation clearly states the overall fit, highlights the strongest matches, and identifies the key gaps (Redux, Storybook, years of experience, and seniority) as most important, with nice-to-have tools correctly treated as secondary; it’s concise and actionable.
- **B, usefulness 4:** It highlights React and TypeScript and distinguishes the required Redux and Storybook gaps from optional tools. It quantifies the experience shortfall, but presents it as an afterthought even though it is a major barrier for this lead role.

### J08 (overall 85)

> You are a strong fit for this Junior Web Developer role (85%). Your strongest matches are HTML, CSS and JavaScript, plus the nice-to-have Tailwind CSS, and your seniority aligns with junior while your work preference includes hybrid. The most important gap is Vue.js, which is listed as a required skill but is missing from your matched skills. You also have about 2.2 years of experience and your work-mode preference (remote, hybrid) matches the posting’s hybrid option.

- **A, faithfulness 5:** All statements match the data: overall score 85, required skills and Tailwind CSS are correctly identified, Vue.js is correctly stated as the missing required skill, seniority and work-mode alignment are accurate, and 2.2 years of experience matches the profile. No unsupported claims about unchecked dimensions like location or languages are made.
- **B, faithfulness 3:** The skills, preferences, and experience are reported accurately. But “strong fit” overstates the verdict: the score is 85%, but Vue.js is a missing requirement.
- **A, usefulness 5:** The explanation highlights the key strengths (core web skills, Tailwind, matching seniority and work mode) and clearly names Vue.js as the single most important gap because it is required. It is concise, uses plain language, and avoids internal terms, giving the candidate clear guidance on what to emphasize and what to improve.
- **B, usefulness 4:** It identifies Vue.js as the top gap because it is required and highlights HTML, CSS, JavaScript, and Tailwind CSS as strengths. It repeats the point about hybrid work.

### J09 (overall 57)

> You are a moderate fit for this Senior Mobile Engineer role (overall 57). Your strongest matches are TypeScript and English, and your preference for remote/hybrid work fits the remote work_mode. The most important gaps are React Native (missing) and the nice-to-have skills Swift and Kotlin (both missing). You have 2.2 years of experience versus the 5+ years requested, and seniority is only partially met for the senior level.

- **A, faithfulness 5:** All statements align with the match data: overall score 57, TypeScript and English matched, work preference fits remote, React Native/Swift/Kotlin are missing, 2.2 vs 5+ years experience, and seniority partially met. There are no unsupported or incorrect claims.
- **B, faithfulness 4:** The moderate verdict fits the score of 57, and the skill, language, experience, and seniority comparisons are accurate. The explanation slightly overstates the importance of optional Swift and Kotlin by grouping them with required React Native.
- **A, usefulness 4:** The explanation clearly identifies key strengths and gaps, explicitly flags the most important missing skills, and mentions the experience and seniority shortfalls. It is concise and actionable, but uses the internal term 'work_mode', which slightly reduces clarity for the candidate.
- **B, usefulness 3:** It identifies TypeScript and English as strengths, but groups required React Native with optional Swift and Kotlin instead of highlighting React Native and the experience shortfall as the main barriers. It also uses the internal term “work_mode.”

### J10 (overall 86)

> Your overall fit is strong — overall score 86 indicates a very good match for this Data Engineer (Medior) role. You fully match the required skills SQL, Python, Apache Spark and dbt, and you meet the experience and language requirements (6.5 years experience and English). Among the nice-to-haves you have Airflow, Snowflake and BigQuery, but Dagster and Kafka are missing. The main non-skill gap is work mode: the role is onsite while you want hybrid, although location (Rotterdam, Netherlands) and seniority (mid) align.

- **A, usefulness 5:** The explanation clearly highlights key strengths (all required skills, experience, languages, several nice-to-haves) and pinpoints the main concern as the onsite vs hybrid work-mode mismatch, without unnecessary detail or internal terms, in under five sentences.
- **B, usefulness 4:** The explanation distinguishes required skills from optional gaps and highlights the onsite-versus-hybrid mismatch. It could be more actionable by telling the candidate to confirm whether onsite work is acceptable and to emphasize concrete examples of using the required skills.

### J11 (overall 79)

> You are a strong fit for this role with an overall match of 79 out of 100. Your strongest matches are Google Cloud, BigQuery, Python and dbt, plus Apache Spark as a nice-to-have, and you meet the English language requirement and have 6.5 years of experience. The most important gaps are the missing required skills Google Cloud Run and Google Cloud Pub/Sub. Additional nice-to-have skills missing are Terraform and Pulumi, though work mode (hybrid) and location (Amsterdam, Netherlands) also align.

- **A, usefulness 5:** The explanation clearly highlights your key strengths, explicitly names the most important gaps (the two missing required skills), and distinguishes them from the less critical nice-to-haves, all in four concise sentences. This makes it easy to decide what to emphasize and what to improve, so it is highly actionable.
- **B, usefulness 4:** It identifies Cloud Run and Pub/Sub as the top gaps because they’re required and highlights the candidate’s relevant strengths. The overstated opening makes the takeaway less clear.

### J12 (overall 67)

> Your overall fit for this Data Engineer role is 67. You match well on Apache Spark and SQL, and you also have the nice-to-have skill dbt; your experience (6.5 years) and English language ability are clear strengths, and your preferred work mode matches the hybrid requirement. The most important gaps are the required Azure technologies: Azure, Azure Functions, Azure Blob Storage, and Databricks are missing. Location is another mismatch since the job is in Brussels, Belgium and that is not met by your profile.

- **A, usefulness 5:** The explanation highlights key strengths (Spark, SQL, dbt, experience, English, hybrid preference) and clearly identifies and prioritizes the main gaps (Azure stack and location). It is concise, uses plain language, and directly helps the candidate understand what matters most for this role.
- **B, usefulness 4:** The explanation highlights Spark, SQL, and dbt as strengths and makes clear that the required Azure stack is a bigger gap than location. It stops short of identifying which part of that stack to address first.

### J13 (overall 78)

> Overall fit is 78, which indicates a solid match for this Data Analyst role. Your strongest matches are SQL and Python, and your language match is English; you also exceed the experience requirement with 6.5 of 2+ years and your preferred work mode is hybrid. The most important gap is the missing required skill Looker. There is also a location mismatch for Oslo, Norway that may affect fit if onsite presence is required.

- **A, usefulness 5:** The explanation clearly highlights key strengths (SQL, Python, English, experience, work mode) and explicitly calls out the most important gap (Looker) plus the location issue, in 4 concise sentences without internal terms. It prioritises which gap matters most and is easy to act on.
- **B, usefulness 4:** It identifies Looker as the main gap because it is required, highlights SQL and Python as strengths, and flags Oslo as a practical concern. The phrase “6.5 of 2+ years” is awkward and makes the experience comparison less clear than it could be.

### J14 (overall 63)

> Overall you are a moderate fit for this Data Scientist role (overall 63). Your strongest matches are Python, Pandas and SQL, plus English, and your 6.5 years of experience exceeds the 2+ year requirement. The most important technical gap is scikit-learn, and you also don’t match the nice-to-have skills Tableau and Power BI. Finally, the role is onsite in Basel, Switzerland while you want hybrid, which is another key mismatch to address.

- **A, faithfulness 5:** All statements match the data: overall score 63, matched skills (Python, Pandas, SQL, English), 6.5 years vs 2+ required, missing scikit-learn and BI tools, and onsite Basel vs candidate’s hybrid preference are all correctly described. The “moderate fit” verdict is consistent with a 63 score. No claims go beyond what the match block supports.
- **B, faithfulness 4:** The moderate verdict fits 63, and the skills, English match, and onsite-versus-hybrid mismatch are accurate. The experience comparison correctly uses the two-year minimum, though it omits the posting’s five-year upper end.
- **A, usefulness 5:** The explanation highlights key strengths (core skills, English, experience) and clearly flags the main gaps, explicitly naming scikit-learn as the most important technical gap and also mentioning the onsite/hybrid mismatch and missing BI tools. It is concise (four sentences), uses plain language, and focuses on what matters most for deciding and acting. This fully meets the top rubric criteria.
- **B, usefulness 4:** It highlights scikit-learn and the onsite requirement as the key gaps and names the strengths to emphasize. It would be more actionable if it explicitly said scikit-learn is required and suggested checking whether onsite work in Basel is feasible before applying.

### J15 (overall 76)

> Overall fit for this role is 76%. You strongly match the technical requirements Java, Spring Boot and Git, you have the nice-to-have Docker, and you meet the language requirements German and English; your work-mode preference (onsite, hybrid) includes the onsite requirement. The most important missing skill is SQL. The role is located in Hamburg, which does not match your location in the profile. Also note the posting is for a junior position while your profile shows 10.3 years of experience, which may affect seniority fit.

- **A, faithfulness 5:** All statements align with the match data: 76% overall fit, matched skills (Java, Spring Boot, Git, Docker), matched languages and work mode, SQL as the only missing required skill, Hamburg vs. Munich location, and junior role vs. 10.3 years of experience are all supported. The note that seniority may be an issue is consistent with the junior posting and the senior profile. There are no unsupported or contradictory claims.
- **B, faithfulness 4:** The score, skill and language matches, and SQL gap are accurate. The profile lists Munich as a location preference, not necessarily as the candidate’s current location.
- **A, usefulness 5:** The explanation clearly states key strengths (core tech stack, Docker, languages, onsite preference) and identifies the main skill gap (SQL) as the most important one, as well as the two contextual mismatches (location and junior vs. senior). It is concise (4 sentences), prioritised, and uses plain language without internal terms. This makes it easy for the candidate to decide how well they fit and what issues to consider.
- **B, usefulness 4:** The explanation highlights SQL as the main skill gap and identifies Java, Spring Boot, and Git as strengths. It could be more actionable by saying explicitly that SQL is the only unmet required skill.

### J16 (overall 89)

> You are a very strong fit for this Backend Engineer, Payments role (overall 89). Your strongest matches are Spring Boot, PostgreSQL, Kafka, plus the nice-to-have skills Kotlin and Java, and you meet the language requirements (German and English) with 10.3 years of experience well above the 4+ year minimum. The main mismatch is work_mode: the role is remote while you want onsite or hybrid. There are no missing required or nice-to-have skills and no missing languages.

- **A, usefulness 5:** The explanation highlights the key strengths (core stack, nice-to-haves, languages, and experience) and clearly identifies the single main issue (remote role vs onsite/hybrid preference). It is concise, prioritised, and gives the candidate a clear view of why they fit well and what the main tradeoff is.
- **B, usefulness 3:** It identifies the remote setup as the main mismatch and names the technical strengths to emphasize. But it uses the internal field name “work_mode” and repeats the skill and language matches in the final sentence.

### J17 (overall 89)

> You are a very strong fit for this Backend Engineer role with an overall match of 89, driven by full matches on the required skills and languages and substantial experience. Your strongest matches are PostgreSQL, Docker, and REST APIs (all required), plus Java, Kotlin, and Kafka from the nice-to-have list, and English as the required language; you also have 10.3 years of experience, well above the minimum. The most important gaps are location — Copenhagen, Denmark is listed but you are not located there — and the missing nice-to-have skills Scala, RabbitMQ, and gRPC. Your work-mode preference aligns with the hybrid requirement, so location is the primary practical barrier to address.

- **A, faithfulness 5:** All statements about scores, matched and missing skills, languages, experience, work mode, and location are directly supported by the match data, and calling the fit "very strong" is appropriate for an overall score of 89 with no missing required skills. The emphasis on location as the main practical barrier matches the only dimension with a 0 score. There are no unsupported or incorrect claims.
- **B, faithfulness 3:** The strong-fit verdict, skill and language matches, and experience are supported. The profile lists Munich as a location preference, but it does not establish that the candidate is not currently in Copenhagen.
- **A, usefulness 5:** The explanation clearly highlights core strengths (all required skills, several nice-to-haves, strong experience, language, and work-mode alignment) and identifies the key gaps, explicitly prioritizing location as the main barrier and secondarily the missing nice-to-have skills. It is concise (four sentences), uses plain language without internal terms, and helps the candidate understand what to emphasize and what might limit their chances.
- **B, usefulness 4:** The explanation identifies Copenhagen as the main practical issue and highlights the required backend skills the candidate should emphasize. It repeats the qualifications and location points instead of using that space to suggest confirming whether the hybrid arrangement is workable.

### J18 (overall 56)

> You are a moderate fit for this role (56%). Your strongest matches are REST APIs, your 10.3 years of experience which exceeds the 5+ year requirement, and the language matches German and English; your preferred work mode (onsite, hybrid) also aligns with the onsite requirement and the role is in Munich at senior level. The most important gaps are missing required skills: C#, .NET, Azure, Azure Functions, Azure Kubernetes Service, and Azure SQL Database. You also don't match the nice-to-have skills Azure DevOps and GitHub Actions.

- **A, usefulness 5:** The explanation highlights key strengths (REST APIs, long experience, languages, work mode/location/seniority) and clearly identifies the core gaps as the missing C#/.NET/Azure stack, distinguishing them from the less critical nice-to-have tools; it’s concise and directly actionable.
- **B, usefulness 3:** It distinguishes required gaps from nice-to-haves and highlights REST APIs and experience as strengths. But it lists all six required gaps without explaining why C# and .NET are central to this role.

### J19 (overall 72)

> You are a strong fit overall (72%) for this Principal Engineer, Search role. Your strongest matches are Java and Kafka, and your 10.3 years of experience meets the posting’s 10+ year requirement; your preferred work_mode (onsite, hybrid) also aligns with the onsite requirement. The most important gap is the missing required skill Elasticsearch. Location is another key mismatch because the role is in Madrid, Spain, and your seniority aligns only partially with the principal level.

- **A, usefulness 4:** The explanation clearly highlights strengths (Java, Kafka, experience, work mode) and names Elasticsearch as the most important gap, while also flagging location and seniority as secondary issues, which is actionable. It uses the internal term "work_mode," which slightly reduces clarity, but still remains focused, concise, and prioritised for the candidate.
- **B, usefulness 3:** The explanation prioritizes Elasticsearch and highlights Java, Kafka, and qualifying experience. The internal term “work_mode” makes it less candidate-friendly.

### J20 (overall 60)

> Your overall fit for this role is 60%. Your strongest matches are Python, fluent English, 6.5 years of experience (exceeding the 5+ year requirement), and alignment with the hybrid work mode and Utrecht location. The most important gaps are Machine learning, PyTorch, LLMs, FastAPI, and pgvector, which are listed as missing. The posting-level seniority is senior and your profile partially matches that requirement.

- **A, usefulness 4:** The explanation clearly states the overall fit, highlights key strengths to emphasize (Python, English, experience, location/work-mode), and identifies all missing required skills as the main gaps. It’s concise and free of internal terms, but it does not distinguish which of the several missing skills is most critical among them.
- **B, usefulness 3:** The explanation identifies relevant strengths but calls all five missing skills equally important. It does not explain that machine learning is central to the role or distinguish that gap from the missing tools.

## How to read this

- Weighted kappa: 1 is perfect agreement, 0 is chance level. Spearman: whether both rank the explanations in the same order. Undefined when a judge gave one grade only.
- The same judge does not repeat itself exactly either, and with 20 explanations one changed grade moves exact agreement by 5 points.
- Agreement does not say which judge is right: no person has graded these.
