# Judges compared: `gpt-5.1` vs `gpt-6.2-sol`

- **A:** `gpt-5.1` with `judge_v2` (2026-12-16)
- **B:** `gpt-6.2-sol` with `judge_v2` (2026-12-16)
- The same 20 explanations, graded by both. The grades are the judges' own, before the checks in code (ADR-020), which apply to both alike.

## Agreement

| Rubric | Exact | Within 1 | Weighted kappa | Spearman | A mean | B mean |
|---|---|---|---|---|---|---|
| faithfulness | 70% | 100% | 0.85 | 0.89 | 4.55 | 4.25 |
| usefulness | 5% | 75% | 0.08 | 0.35 | 4.90 | 3.70 |

## Grades given

| Rubric | Judge | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| faithfulness | A | 0 | 0 | 4 | 1 | 15 |
| faithfulness | B | 0 | 3 | 2 | 2 | 13 |
| usefulness | A | 0 | 0 | 1 | 0 | 19 |
| usefulness | B | 0 | 0 | 6 | 14 | 0 |

## Problems named

| Problem | Both | A only | B only |
|---|---|---|---|
| `unsupported_claim` | J03 | - | J01, J08, J13, J15 |
| `verdict_mismatch` | J08, J11, J13, J15 | - | - |
| `internal_terms` | - | - | J16 |
| `no_priorities` | - | - | J02, J03, J18, J20 |

## Different grades

### J01 (overall 100)

> You look like an excellent fit for this Backend Engineer (Python) role, with a complete match on the core requirements and strong alignment overall. Your strongest matches are Python, FastAPI, PostgreSQL, Redis, Docker, and GitHub Actions, and you also match the nice-to-have Kubernetes. You also meet the experience expectation with 8.2 years, and you match the required English level, plus the Berlin, Germany location and hybrid work mode. The only thing not stated on either side is seniority, so that piece can’t be compared directly.

- **A, faithfulness 5:** All statements align with the match data: full required skills and Kubernetes are matched, experience is 8.2 vs 3+ required, language/location/work mode all match, and seniority is indeed not stated on either side. Calling the fit “excellent” is appropriate for a 100 overall score with no missing required skills.
- **B, faithfulness 4:** The excellent-fit verdict is supported by the 100 score, and the skills, experience, English, and preferences are reported accurately. The posting does not specify seniority, but the candidate lists a senior title and preference, so saying it is unstated on both sides is imprecise.
- **A, usefulness 5:** The explanation clearly highlights the main strengths to emphasize (full core tech stack, Kubernetes, experience, language, location, work mode) and correctly notes the only non-comparable aspect (seniority) without overcomplicating things. It is concise (four sentences), uses plain language, and gives the candidate a clear sense they are a very strong match with no real gaps to address.
- **B, usefulness 4:** It distinguishes the required skills from optional Kubernetes and makes clear there are no core gaps. It could better guide the application by pointing to the candidate’s high-volume FastAPI work rather than just listing the matching tools.

### J03 (overall 53)

> You have a moderate fit for this Data Platform Engineer role: your experience and language alignment are strong, but several core cloud and data tooling requirements are missing. Your strongest matches are Python, Terraform, and English, and your 8.2 years of experience exceeds the 4+ years asked for. The biggest gaps are Google Cloud, Google Cloud Run, BigQuery, Google Cloud Pub/Sub, and dbt, plus the nice-to-have Pulumi and Apache Spark. The location is also a mismatch because the role is in Amsterdam, Netherlands while your preference is remote.

- **A, faithfulness 4:** Most of the explanation matches the data: moderate fit matches the 53 score, Python/Terraform/English and experience are correctly described, and the missing skills are listed accurately. However, it claims the location mismatch is because your preference is remote, while the profile shows preferences for both hybrid and remote and specific cities (Berlin, Hamburg), so that reason is not supported by the match data.
- **B, faithfulness 3:** The moderate verdict and reported skill and language matches are supported. Amsterdam is a location mismatch because the candidate lists Berlin and Hamburg, not because they prefer remote work; they also accept hybrid work.
- **A, usefulness 5:** The explanation clearly states the overall fit, highlights key strengths (experience, Python, Terraform, English), and identifies the main missing skills as the biggest gaps, plus notes the location issue; this directly helps decide and act. It is concise, prioritised, and uses no internal terms.
- **B, usefulness 3:** The explanation highlights Python, Terraform, and experience, but it groups all five required gaps together and adds two optional tools without identifying which gaps to address first. The location explanation also obscures that hybrid work matches the candidate’s preferences.

### J04 (overall 94)

> You look like a very strong fit for this Backend Engineer role overall. You match all of the required skills: Python, PostgreSQL, Docker, Git, and pytest, and you also match the English requirement. Your experience is also a strong plus at 8.2 years, which is above the 3+ years asked for. The main gap is location, since the role is in Vienna, Austria and that does not match your profile, while your preferred work mode does align with the hybrid setup.

- **A, usefulness 5:** The explanation clearly highlights the candidate’s key strengths (required skills, English, experience, and work mode) and identifies the primary gap as location, explaining it concisely. It prioritises the location issue as the main gap and stays within four sentences without internal terms or repetition, giving the candidate clear points to emphasise and the one concern to consider.
- **B, usefulness 4:** It identifies Vienna as the main practical hurdle and highlights the candidate’s skills and experience. It could be more actionable by suggesting the candidate confirm whether they can meet the Vienna office requirement and lead with a concrete example of their Python backend work.

### J05 (overall 76)

> You are a strong technical match for this role, with solid overall fit. You match all of the required skills: Python, Django, and PostgreSQL, and you also have the nice-to-have skills Docker and Kubernetes, plus 8.2 years of experience, which is above the minimum. The main gaps are that the role requires fluent Dutch and English, but only English is matched, and the job is onsite in Eindhoven while your preference is hybrid or remote.

- **A, usefulness 5:** The explanation clearly highlights the key strengths (all core and nice-to-have skills plus strong experience) and pinpoints the two main issues (missing Dutch and onsite location vs. remote/hybrid preference). It implicitly prioritises these as the main gaps that could affect fit while staying concise and actionable. No internal terms, no repetition, and only three sentences.
- **B, usefulness 4:** The explanation highlights the technical strengths and identifies Dutch and onsite work as the main barriers. It could make the decision clearer by distinguishing fluent Dutch as a stated requirement from hybrid or remote work as the candidate’s preference.

### J06 (overall 89)

> You look like a strong fit for this Senior Frontend Engineer role, especially on the core stack and the remote setup. You match React, TypeScript, and Next.js, and you also have Jest as a nice-to-have; English is a full match as well. The main gaps are Vitest and GraphQL, and the seniority alignment is a bit lighter than the role calls for. Overall, your profile lines up well with the posting, with the biggest strength being the required frontend skills.

- **A, usefulness 5:** The explanation clearly highlights the main strengths (required frontend stack, remote fit, English) and pinpoints the key gaps (Vitest, GraphQL, slightly lower seniority) while indicating which are the “main gaps” and the “biggest strength.” It’s concise at four sentences, uses plain language, and gives the candidate clear areas to focus on and address.
- **B, usefulness 3:** It identifies the required frontend stack as the strongest selling point and flags the relevant gaps. But it calls Vitest and GraphQL the main gaps without noting that they’re optional, downplays the seniority mismatch, and repeats the opening verdict in the final sentence.

### J07 (overall 43)

> You have a partial fit for this Lead Frontend Engineer role, with the strongest alignment in React and TypeScript. The main gaps are Redux and Storybook, and you also do not match the preferred Playwright or Cypress experience. Your background is also lighter than the 7+ years requested, and the role is at lead seniority, which is another important mismatch. On the plus side, your work mode preference fits the hybrid setup.

- **A, usefulness 5:** The explanation highlights the key strengths (React and TypeScript) and clearly identifies the most important gaps: missing Redux/Storybook, lack of Playwright/Cypress, insufficient years of experience, and lead-level mismatch. It briefly notes a positive (work mode fit), is concise, prioritised, and uses plain language without internal terms or repetition.
- **B, usefulness 4:** It highlights React and TypeScript as strengths and separates the main skill gaps from the optional testing tools. It could better guide the application decision by stating that Redux and Storybook are required and clarifying how the experience and lead-level gaps rank against them.

### J08 (overall 85)

> You look like a strong fit for this Junior Web Developer role, with an overall match that is comfortably high. Your biggest strengths are HTML, CSS, JavaScript, and Tailwind CSS, and the role also aligns well with your junior level and preference for remote or hybrid work. The main gap is Vue.js, which is the only required skill missing from the posting. Location is the one area not fully compared here, since the candidate profile only gives Europe rather than Ghent, Belgium.

- **A, faithfulness 3:** All specific skills, work mode, seniority, and the Vue.js gap are accurately described, as is the incomplete location comparison. However, calling the candidate a "strong fit" overstates the fit given there is a missing required skill, which conflicts with the rubric for such verdicts.
- **B, faithfulness 2:** Despite the score of 85, “strong fit” overstates the match because Vue.js is required and missing from the candidate’s profile, not from the posting. The listed skill matches are accurate, but the work-mode match is for hybrid, not remote.
- **A, usefulness 5:** The explanation clearly highlights the key strengths (core web skills, Tailwind, junior level, hybrid preference) and pinpoints Vue.js as the single main gap, making it easy for the candidate to act. It is concise, prioritised, and avoids internal terms.
- **B, usefulness 4:** The explanation highlights relevant strengths and correctly singles out Vue.js as the main gap, but saying it is missing from the posting obscures what the candidate needs to address.

### J09 (overall 57)

> You look like a moderate fit for this Senior Mobile Engineer (React Native) role overall. Your strongest matches are TypeScript and English, and the remote work setup also aligns with what you want. The biggest gap is React Native, which is a required skill here, and you also do not match the nice-to-have skills Swift or Kotlin. Your experience is below the 5+ years they want, at 2.2 years, so this role would likely be a stretch unless you can show especially strong relevant mobile work.

- **A, usefulness 5:** The explanation highlights the key strengths (TypeScript, English, remote fit) and clearly identifies the most important gaps (React Native as required and shorter experience), while also noting missing nice-to-haves. It clearly frames why the role would be a stretch, helping the candidate decide and act, in under five sentences with no internal terms or fluff.
- **B, usefulness 4:** It identifies React Native as the biggest gap, distinguishes optional skills from requirements, and explains why the experience shortfall makes the role a stretch. It could more directly tell the candidate to emphasize their TypeScript work rather than simply naming it as a match.

### J10 (overall 86)

> You are a strong fit for this Data Engineer role, with your profile aligning well to the core requirements and the overall match coming out high. You match all required skills: SQL, Python, Apache Spark, and dbt, and you also bring nice-to-have experience with Airflow, Snowflake, and BigQuery. Your experience level and English both fit well, and the main gap is the work mode preference: the role is onsite while you want hybrid. The only other missing nice-to-have skills are Dagster and Kafka.

- **A, usefulness 5:** It clearly highlights key strengths (all core skills, relevant nice-to-haves, experience, language) and identifies the primary concern as onsite vs hybrid work mode, with minor gaps in Dagster and Kafka. The explanation is brief, prioritised, and written in plain language, giving the candidate a clear sense of fit and what really matters. There is no repetition or internal jargon and it stays within 5 sentences.
- **B, usefulness 4:** It identifies onsite versus hybrid as the main issue, distinguishes Dagster and Kafka as optional, and names the technical strengths to highlight. The opening repeats the core-fit point without adding much.

### J11 (overall 79)

> You look like a strong fit for this Data Platform Engineer role overall. Your best matches are Google Cloud, BigQuery, Python, and dbt, and you also match English plus the hybrid Amsterdam setup. The main gaps are Google Cloud Run and Google Cloud Pub/Sub, and on the nice-to-have side you only match Apache Spark while Terraform and Pulumi are missing. Your 6.5 years of experience also clears the 4+ year requirement.

- **A, usefulness 5:** It clearly highlights the key strengths (core required skills, language, location/work mode, and experience) and the most important gaps (Google Cloud Run and Pub/Sub, then Terraform and Pulumi) in 4 concise sentences. The prioritization between required and nice-to-have gaps is clear and there are no internal terms or repetition, giving the candidate concrete focus areas.
- **B, usefulness 4:** It prioritizes Cloud Run and Pub/Sub over the optional gaps and names the strengths to emphasize. It would be clearer if it explicitly said that both tools are required.

### J12 (overall 67)

> You are a decent fit for this Data Engineer role, with a solid overall match driven by your experience and several key technical overlaps. Your strongest matches are Apache Spark, SQL, dbt, and English, and you also meet the hybrid work preference and the 3+ years of experience requirement. The main gaps are Azure, Azure Functions, Azure Blob Storage, and Databricks, which are central to the role. The location is also a mismatch because the job is in Brussels, Belgium.

- **A, usefulness 5:** The explanation clearly highlights the key strengths to emphasize (Spark, SQL, dbt, language, experience, work mode) and pinpoints the most important gaps (Azure stack and location) as central issues. It is concise, in plain language, and prioritizes what matters most for the candidate’s decision. It stays within 3–5 sentences without repetition or internal terms.
- **B, usefulness 4:** It highlights Spark and SQL as strengths and puts the required technical gaps ahead of the location mismatch. Grouping Azure, Azure Functions, and Azure Blob Storage as one Azure experience gap would make the priorities clearer.

### J13 (overall 78)

> You look like a strong fit for this Data Analyst role overall, especially because you match SQL, Python, and English, and you have more than enough experience for the level they want. The main gap is Looker, which is one of the required skills and is the biggest thing keeping the match from being even stronger. Your preference for hybrid work also aligns well with the posting. The only notable mismatch is location, since the role is in Oslo, Norway.

- **A, faithfulness 3:** It correctly identifies SQL, Python, English, hybrid work, experience, Looker as the missing required skill, and location as the mismatch, but calling you a "strong fit" overstates the match given a 78 score and a missing required skill. The phrase "for the level they want" is consistent with the 2+ years requirement and your 6.5 years. Overall verdict is the main inaccuracy.
- **B, faithfulness 2:** “Strong fit” overstates a score of 78 with a required skill missing. SQL, Python, English, experience, and hybrid work are reported accurately, but calling location the “only notable mismatch” contradicts the explanation’s own identification of Looker as the main gap.
- **A, usefulness 5:** It highlights your main strengths (SQL, Python, English, experience, hybrid fit) and clearly flags Looker as the key gap and location as the other issue, prioritising what matters. It is concise, in plain language, and directly actionable without repetition or internal terms.
- **B, usefulness 4:** The explanation clearly prioritizes Looker because it is required and identifies SQL, Python, and experience as strengths. Flagging Oslo helps the candidate decide whether to apply, but calling it the only notable mismatch blurs that priority.

### J14 (overall 63)

> You are a decent fit for this Data Scientist role, with strong alignment on the core technical requirements and a few important gaps. You match Python, Pandas, and SQL, and you also exceed the experience requirement with 6.5 years plus fluent English. The main missing required skill is scikit-learn, and you do not match the nice-to-have tools Tableau or Power BI. The biggest practical mismatch is that the role is onsite in Basel, Switzerland while you want hybrid, and the location is also not a fit.

- **A, faithfulness 5:** All statements align with the match data: required skills (Python, Pandas, SQL matched; scikit-learn missing), experience (6.5 years vs 2+), fluent English, missing Tableau/Power BI, and the onsite Basel vs hybrid/location preference mismatch are all correctly described. Calling the fit “decent” is consistent with an overall score of 63 and the one missing required skill.
- **B, faithfulness 4:** The “decent fit” verdict fits the score of 63, and the skill, language, work-mode, and location comparisons are accurate. “Exceed the experience requirement” is slightly imprecise: 6.5 years exceeds both the minimum and the upper end of the advertised 2–5-year range.
- **A, usefulness 5:** The explanation highlights the main strengths (core technical skills, experience, English) and clearly prioritises the key gaps: missing scikit-learn and the major practical issue of onsite Basel vs hybrid/location. It stays concise, avoids internal terms, and makes clear which gaps matter most and why, giving the candidate actionable insight.
- **B, usefulness 4:** It identifies scikit-learn as the required skill gap, distinguishes it from optional tools, and makes clear that onsite work is the biggest practical mismatch. The location point is vague; naming the candidate’s preferred Dutch cities would make it more concrete.

### J15 (overall 76)

> You look like a strong overall fit for this Junior Softwareentwickler Java role. Your biggest matches are Java, Spring Boot, and Git, plus Docker as a nice-to-have, and you also match the German and English requirements. The main gap is SQL, and the posting is for Hamburg onsite, so the location and junior level are not aligned with your profile. The experience requirement is not a blocker here, and your background appears to exceed what the posting asks for.

- **A, faithfulness 3:** Most details are correct: Java, Spring Boot, Git, Docker, and both languages match, SQL is the only main skill gap, and location/junior level misalignment and excess experience are accurate. However, calling you a "strong overall fit" overstates the match given an overall score of 76 and a missing required skill (SQL), which conflicts with the rubric for such a verdict. This mismatch lowers the faithfulness score.
- **B, faithfulness 2:** “Strong overall fit” overstates a score of 76 with SQL missing. The candidate’s experience exceeds the posted 0–2 year range, but the match data does not establish that this won’t be a blocker.
- **A, usefulness 5:** It clearly highlights key strengths (core tech stack, Docker, languages), identifies SQL as the main skills gap, and points out the location and seniority misalignment plus that your experience is above the requirement. It implicitly prioritises SQL as the main gap and is concise and easy to act on without internal terms or repetition. This makes it very helpful for deciding how to proceed and what to emphasise.
- **B, usefulness 4:** The explanation identifies SQL as the main gap, highlights Java, Spring Boot, and Git, and flags the Hamburg and junior-level mismatches. The reassurance about experience could lead the candidate to discount the seniority mismatch.

### J16 (overall 89)

> You are a very strong fit for this Backend Engineer, Payments role, with most of the posting’s key requirements already matching well. You match all required skills — Spring Boot, PostgreSQL, and Kafka — and you also match the nice-to-have skills Kotlin and Java, which makes your technical profile especially aligned. You also meet the experience and language requirements, with 10.3 years of experience and German and English both matched. The main gap is work_mode: the role is remote, while you prefer onsite and hybrid.

- **A, usefulness 5:** The explanation clearly highlights your key strengths (all required and nice-to-have skills, plus experience and languages) and identifies the single main concern (remote role vs onsite/hybrid preference). It is concise, prioritised, and free of internal terms, giving you clear points to weigh and to emphasize. This directly helps you decide whether the remote setup is acceptable given the strong technical and experience fit.
- **B, usefulness 3:** It identifies the remote setup as the main gap and names the candidate’s technical strengths, but uses the internal field name “work_mode” instead of plain language.

### J17 (overall 89)

> You are a strong fit for this Backend Engineer role, with your experience and skills lining up well with most of the core requirements. You match all required skills: PostgreSQL, Docker, and REST APIs, and you also bring Java, Kotlin, and Kafka from the nice-to-have list. The main gaps are location, since the role is in Copenhagen, Denmark, and the remaining nice-to-have skills Scala, RabbitMQ, and gRPC. You also meet the English requirement, and the hybrid work mode aligns well with your preference.

- **A, usefulness 5:** The explanation highlights key strengths (all required skills plus several nice-to-haves, English, and work-mode alignment) and clearly identifies the main gaps, emphasizing location and remaining nice-to-have skills. It is concise (four sentences), uses plain language without internal terms, and makes it clear what matters most for the candidate’s decision. This makes it easy for the candidate to understand and act on.
- **B, usefulness 4:** It clearly separates required strengths from optional skill gaps and flags Copenhagen. It could be more actionable by making clear that working in Copenhagen is the first thing to resolve, given the candidate’s Munich preference.

### J18 (overall 56)

> You are a moderate fit for this Senior .NET Developer role: your experience, location, seniority, work mode, and languages line up well, but several core technical requirements are still missing. Your strongest matches are REST APIs, German, English, seniority, and onsite work in Munich, and you also have 10.3 years of experience, which clears the 5+ year requirement. The main gaps are C#, .NET, Azure, Azure Functions, Azure Kubernetes Service, and Azure SQL Database, and you do not match either Azure DevOps or GitHub Actions as nice-to-have skills. Overall, the role fits your background and logistics well, but the missing Microsoft and Azure stack skills are the biggest barrier.

- **A, usefulness 5:** The explanation clearly highlights the key strengths (experience, location, languages, seniority, REST APIs) and pinpoints the main blocking gaps as the Microsoft/Azure stack, explaining these are the biggest barrier. It is concise, prioritised, under five sentences, and uses plain language without internal terms.
- **B, usefulness 3:** It identifies the Microsoft and Azure stack as the main barrier and highlights REST APIs and experience as strengths. But it lists six required gaps without distinguishing the foundational C# and .NET gaps from the Azure service gaps, and repeats the overall verdict.

### J19 (overall 72)

> You have a solid overall fit for this Principal Engineer, Search role, mainly because your Java and Kafka experience align well and you meet the experience expectation. The biggest gap is Elasticsearch, which is a required skill for this search-focused position. Your onsite preference also matches, but the location is a mismatch because the role is in Madrid, Spain. Seniority is somewhat aligned, though the role is principal and the match suggests there is still some distance there.

- **A, usefulness 5:** The explanation highlights key strengths (Java, Kafka, and sufficient experience) and clearly identifies Elasticsearch as the biggest gap and why it matters (required for the search-focused role). It also flags secondary issues (location mismatch and partial seniority alignment) without overloading detail. The gaps are prioritized and the language is clear and actionable within four sentences.
- **B, usefulness 4:** It names Elasticsearch as the top gap, explains why it matters for a search role, and highlights Java, Kafka, and experience as strengths. The final sentence is vague about the seniority gap: it could contrast the principal role with the candidate’s senior and lead preferences.

### J20 (overall 60)

> You have a moderate fit for this Senior Machine Learning Engineer role: some key basics line up, but several core technical requirements are still missing. Your strongest matches are Python, English, and the practical fit on experience, location, and hybrid work mode, since you have 6.5 years and want hybrid in Utrecht, Netherlands. The biggest gaps are Machine learning, PyTorch, LLMs, FastAPI, and pgvector, which are central to the posting. The seniority level is also only a partial match, so this looks closer to a stretch unless you can show relevant experience in those missing areas.

- **A, usefulness 5:** The explanation clearly highlights the main strengths (Python, English, strong experience, and practical fit) and names the key gaps (machine learning, PyTorch, LLMs, FastAPI, pgvector) as central, and flags seniority as a secondary concern. It makes clear this is a stretch mainly due to missing core technical skills, helping the candidate decide and focus on what to build or demonstrate. It is concise, prioritised, and avoids internal terms.
- **B, usefulness 3:** It identifies Python and the other strengths, but treats all five missing skills as equally important. It would be more actionable if it singled out machine learning as the core gap for this role.

## How to read this

- Weighted kappa: 1 is perfect agreement, 0 is chance level. Spearman: whether both rank the explanations in the same order. Undefined when a judge gave one grade only.
- The same judge does not repeat itself exactly either, and with 20 explanations one changed grade moves exact agreement by 5 points.
- Agreement does not say which judge is right: no person has graded these.
