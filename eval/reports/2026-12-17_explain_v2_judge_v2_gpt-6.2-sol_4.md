# Judge run: `explain_v2` graded by `judge_v2` on `gpt-6.2-sol`

2026-12-17 01:02 UTC · commit `0c2675f`

| | |
|---|---|
| Pairs | 20 (0 without a verdict) |
| Explainer models | `gpt-5.4-mini-2026-03-17` |
| API calls | 60, 0 failed, $0.1411 |

## Grades

Final: the judge's grade, lowered to its rubric's cap where a check in code proves a violation (ADR-020). The counts are of final grades.

| Rubric | Judge mean | Final mean | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|---|
| faithfulness | 4.85 | **4.85** | 0 | 0 | 0 | 3 | 17 |
| usefulness | 3.95 | **3.95** | 0 | 0 | 1 | 19 | 0 |

## Problems found

| Problem | Judge | Checks in code | Either |
|---|---|---|---|
| `unsupported_claim` | 1 | - | 1 of 20 |
| `no_priorities` | 2 | - | 2 of 20 |

## By pair

Grades are the judge's; an arrow shows where a check in code lowered one (ADR-020).

| Pair | Posting | Profile | Overall | Faithfulness | Usefulness | Problems |
|---|---|---|---|---|---|---|
| J01 | 001 | backend_python | 100 | 5 | 4 |  |
| J02 | 004 | backend_python | 67 | 4 | 3 | no_priorities |
| J03 | 011 | backend_python | 53 | 5 | 4 |  |
| J04 | 021 | backend_python | 94 | 5 | 4 |  |
| J05 | 014 | backend_python | 76 | 5 | 4 |  |
| J06 | 002 | frontend_junior | 89 | 5 | 4 |  |
| J07 | 022 | frontend_junior | 43 | 4 | 4 | unsupported_claim |
| J08 | 026 | frontend_junior | 85 | 5 | 4 |  |
| J09 | 037 | frontend_junior | 57 | 5 | 4 |  |
| J10 | 003 | data_engineer | 86 | 5 | 4 |  |
| J11 | 011 | data_engineer | 79 | 5 | 4 |  |
| J12 | 020 | data_engineer | 67 | 5 | 4 |  |
| J13 | 027 | data_engineer | 78 | 5 | 4 |  |
| J14 | 033 | data_engineer | 63 | 5 | 4 |  |
| J15 | 005 | java_backend | 76 | 5 | 4 |  |
| J16 | 016 | java_backend | 89 | 5 | 4 |  |
| J17 | 018 | java_backend | 89 | 5 | 4 | no_priorities |
| J18 | 012 | java_backend | 56 | 4 | 4 |  |
| J19 | 023 | java_backend | 72 | 5 | 4 |  |
| J20 | 030 | data_engineer | 60 | 5 | 4 |  |

## Explanations and reasons

### J01: Strong fit: every required skill matches

Posting 001, profile `backend_python`, overall 100.

> You are a strong fit for this role (100). Your Python, FastAPI, PostgreSQL, and Redis match; at Ostwind Mobility you used Python and FastAPI, and you built and ran the booking API there. There are no gaps or mismatches listed, so show the Ostwind Mobility work first when you apply.

- **Faithfulness 5:** The 100 score and lack of listed gaps support the strong-fit verdict. The four named skills and the Ostwind booking API work are documented.
- **Usefulness 4:** With no gaps to prioritize, the advice to lead with the Ostwind booking API is actionable. The explanation repeats Python and FastAPI instead of using that space to highlight the API’s two million daily requests.

### J02: AWS matched only through its services (via)

Posting 004, profile `backend_python`, overall 67.

> You are a good fit for this Site Reliability Engineer role (67). Your AWS, AWS Lambda, Amazon S3 and Kubernetes match; at Ostwind Mobility you used Python and Terraform, and you built and ran the booking API there. Amazon ECS, Amazon RDS and Prometheus are required and missing; 2 more required skills are missing too. The role is in Dublin, Ireland, while you prefer Berlin and Hamburg. Show your Ostwind Mobility work first when you apply.

- **Faithfulness 4:** The 67 score supports a qualified positive verdict, and the stated gaps, work history, and location preferences are accurate. The AWS match is supported through Amazon S3, but the explanation does not make that connection clear.
- **Usefulness 3:** Leading with the Ostwind Mobility work is actionable, and the Dublin comparison is useful. But the explanation gives no reason to prioritize ECS, RDS, and Prometheus over the other gaps, and it leaves Grafana and Linux unnamed.

### J03: Wrong cloud: Google Cloud services all missing

Posting 011, profile `backend_python`, overall 53.

> You are a moderate fit for this Data Platform Engineer role (53). Your Python matches; in your current Senior Backend Engineer role at Ostwind Mobility you used Python and Terraform, and you built and ran the booking API there. Google Cloud is the first gap to look at, because Google Cloud Run and BigQuery belong to it; dbt and Google Cloud Pub/Sub are missing too. The role is in Amsterdam, Netherlands, while you prefer Berlin or Hamburg. Before applying, consider whether Amsterdam is a location you would want to show first.

- **Faithfulness 5:** A moderate fit is consistent with 53. The Python and Terraform experience, booking API work, missing skills, and location preferences are all supported.
- **Usefulness 4:** It prioritizes Google Cloud and explains why, while highlighting relevant Python and Terraform experience. The final suggestion to “show” Amsterdam first is vague; the practical question is whether the candidate can work hybrid there.

### J04: Strong fit with a different city

Posting 021, profile `backend_python`, overall 94.

> You are a strong fit for this Backend Engineer role (94). Your Python, PostgreSQL, Docker, and Git match; at Ostwind Mobility you used Python and Docker, and you built and ran the booking API there. The only mismatch is location: the role is in Vienna, Austria, while you prefer Berlin and Hamburg. Show your Ostwind Mobility work first when you apply.

- **Faithfulness 5:** The 94 score supports the strong-fit verdict. The listed skills and Ostwind Mobility work are documented, and Vienna is the only mismatch found in the comparison.
- **Usefulness 4:** It identifies Vienna as the deciding issue and gives a concrete application tip: lead with the Ostwind Mobility booking API. It could make the strength of the fit clearer by noting that all five required skills match, including pytest.

### J05: Skills fit, but required Dutch is missing

Posting 014, profile `backend_python`, overall 76.

> You are a good fit for this Python Developer role (76). Your Python, Django, PostgreSQL, Docker, and Kubernetes match; at Lindgren Software you used Python and Django, and you developed a Django platform for insurance brokers there and set up its CI pipelines. Dutch is the required language that is missing. The role is onsite in Eindhoven, while you prefer hybrid and remote work and locations in Berlin and Hamburg. Show Lindgren Software first when you apply.

- **Faithfulness 5:** “Good fit” is consistent with a score of 76, and the technical matches, Lindgren experience, missing Dutch requirement, and work preferences are all supported.
- **Usefulness 4:** The explanation flags Dutch as required, identifies the onsite mismatch, and gives a concrete example to lead with. The Lindgren sentence repeats the Django point, and the closing advice could make clearer that the candidate should check the Dutch and onsite requirements before applying.

### J06: Junior for a senior role; only a region as location preference

Posting 002, profile `frontend_junior`, overall 89.

> You are a strong fit for this role (89). Your React, TypeScript, Next.js and English match; at Studio Lumen you used React and TypeScript, and you built marketing sites and a customer portal for small businesses there. Vitest and GraphQL are optional skills and missing. The role is senior, while you prefer junior or mid. Show Studio Lumen first, since that is the closest work to this role.

- **Faithfulness 5:** The strong-fit verdict is supported by the 89 score and all required skills matching. The explanation accurately describes the Studio Lumen work, the missing optional skills, and the difference between the role’s seniority and the candidate’s preferences.
- **Usefulness 4:** Leading with Studio Lumen is concrete advice, and calling Vitest and GraphQL optional puts those gaps in perspective. The explanation could be clearer that the senior-level expectation is the main point to assess before applying.

### J07: Junior for a lead role

Posting 022, profile `frontend_junior`, overall 43.

> You are a limited fit for this role (43). Your React and TypeScript match; at Studio Lumen you used React and TypeScript, and you built marketing sites and a customer portal for small businesses there. Redux and Storybook are the gaps to look at first, and you are short on experience too: 2.2 of 7+ years. The role is for lead level, while your preferences are remote or hybrid and Europe, so the mismatch to settle is the lead requirement; before applying, ask whether they would consider someone with your current level.

- **Faithfulness 4:** The limited-fit verdict, React and TypeScript experience, required skill gaps, and 2.2 years against a 7+ year requirement are all supported. The last sentence identifies a real lead-level mismatch but awkwardly links it to work-mode and location preferences rather than the candidate’s junior or mid-level preference.
- **Usefulness 4:** It prioritizes Redux and Storybook, gives concrete React and TypeScript strengths to emphasize, and suggests checking whether the employer is flexible on level. The reference to remote or hybrid work and Europe distracts from that decision.

### J08: Junior role, but Vue.js instead of React

Posting 026, profile `frontend_junior`, overall 85.

> You are a good fit for this role (85). Your HTML, CSS, JavaScript, and Tailwind CSS match; at Studio Lumen you used React and Tailwind CSS, and you built marketing sites and a customer portal for small businesses there. Vue.js is the required skill that is missing. A good next step is to show the Studio Lumen work first.

- **Faithfulness 5:** The 85 score supports the qualified “good fit” verdict, and the explanation correctly identifies Vue.js as the only missing required skill. The matched skills and Studio Lumen work are supported by the profile.
- **Usefulness 4:** It singles out Vue.js as the required gap and gives a concrete portfolio recommendation. It repeats Tailwind CSS and could make the next step more useful by explaining how to address the Vue.js gap.

### J09: React Native role for a React developer

Posting 037, profile `frontend_junior`, overall 57.

> You are a moderate fit for this role (57). Your TypeScript matches; in your Frontend Developer role at Studio Lumen, you used TypeScript, and you built marketing sites and a customer portal there. React Native is the gap to look at first, because the job title names it. The role is remote, and you prefer remote or hybrid work; before applying, ask whether they would consider someone with 2.2 years of experience for a senior role.

- **Faithfulness 5:** “Moderate fit” fits the score of 57. The TypeScript experience, React Native gap, remote preference, and 2.2 years of experience are all supported.
- **Usefulness 4:** It puts React Native first and gives concrete TypeScript experience to highlight. Asking about the experience threshold is actionable, but the explanation should state that the posting asks for at least five years.

### J10: Close fit with nice-to-have alternatives

Posting 003, profile `data_engineer`, overall 86.

> You are a strong fit for this role (86). Your SQL, Python, Apache Spark and dbt match; at Noordzee Retail you used Python and dbt, and you own the pipelines behind the sales forecasts of 300 shops there. Dagster and Kafka are optional skills that are missing. The role is onsite, while you want hybrid work in Amsterdam, Utrecht, and Rotterdam. Show Noordzee Retail first, since that is the closest work to this role.

- **Faithfulness 5:** The strong-fit verdict is supported by the score of 86 and all four required skills matching. The Noordzee Retail example, missing optional skills, and onsite-versus-hybrid mismatch are all supported.
- **Usefulness 4:** It gives a concrete strength to lead with and distinguishes optional skill gaps from the onsite requirement. It could make the decision clearer by explicitly flagging onsite work as the main point to resolve before applying.

### J11: Good fit on Google Cloud

Posting 011, profile `data_engineer`, overall 79.

> You are a good fit for this Data Platform Engineer role (79). Your Google Cloud, BigQuery, Python, and dbt match; at Noordzee Retail you used Python and dbt, and you own the pipelines behind the sales forecasts of 300 shops there. Google Cloud Run and Google Cloud Pub/Sub are the required skills that are missing. The role is hybrid in Amsterdam, which matches your hybrid preference and Amsterdam area preference, so I’d show the Noordzee Retail work first.

- **Faithfulness 5:** “Good fit” is consistent with 79, and the four matched skills and two missing requirements are correct. The Noordzee Retail example and the Amsterdam hybrid preferences are supported by the profile.
- **Usefulness 4:** It highlights Cloud Run and Pub/Sub as the required gaps and gives a concrete project to feature. The final sentence does not explain why the hybrid and location match makes the Noordzee Retail project the best example to lead with.

### J12: Azure role for a Google Cloud data engineer

Posting 020, profile `data_engineer`, overall 67.

> You are a moderate fit for this Data Engineer role (67). Your Apache Spark and SQL match; at Polder Analytics you used Apache Spark, and you moved reporting from spreadsheets to BigQuery, then built Spark jobs for client data there. Azure and Databricks are the gaps to look at first; Azure Functions and Azure Blob Storage belong to Azure, and Databricks is required and missing. The job is in Brussels, Belgium, while you prefer Amsterdam, Utrecht, and Rotterdam, and you want hybrid work, which does fit. Show your Polder Analytics work first before applying.

- **Faithfulness 5:** The moderate verdict fits the score of 67. The Spark and SQL matches, Polder Analytics work, four missing skills, and location and hybrid comparisons are all supported.
- **Usefulness 4:** It prioritizes Azure and Databricks, groups the two Azure services under the same gap, and points to Polder Analytics as evidence to highlight. The Polder sentence repeats the Spark point and gives the BigQuery reporting migration more attention than it needs.

### J13: Analyst role, Looker missing

Posting 027, profile `data_engineer`, overall 78.

> You are a good fit for this Data Analyst role (78). Your SQL and Python match; in your current Data Engineer role at Noordzee Retail, you used Python and SQL, and you own the pipelines behind the sales forecasts of 300 shops there. Looker is the required gap to look at first; it is required and missing. The job is in Oslo, Norway, while you prefer Amsterdam, Utrecht, and Rotterdam, and you already want hybrid work. Show the Noordzee Retail work first when you apply.

- **Faithfulness 5:** “Good fit” is consistent with 78, and the explanation correctly identifies SQL and Python as matches and Looker as the missing requirement. The Noordzee Retail example, Oslo location, and hybrid preference are all supported.
- **Usefulness 4:** It puts Looker first because it is required and gives the candidate a concrete example to lead with. The Looker sentence repeats that it is required instead of using that space to suggest a next step.

### J14: Data science role: scikit-learn missing

Posting 033, profile `data_engineer`, overall 63.

> You are a moderate fit for this role (63). Your Python, Pandas, and SQL match; at Noordzee Retail you used Python and SQL, and you own the pipelines behind the sales forecasts of 300 shops there. scikit-learn is required and missing. The role is onsite in Basel, Switzerland, while you want hybrid and prefer Amsterdam, Utrecht, or Rotterdam. If you apply, show the Noordzee Retail work first.

- **Faithfulness 5:** The moderate verdict fits the score of 63. The skill matches, missing scikit-learn requirement, Noordzee Retail example, and location and work-mode preferences are all supported.
- **Usefulness 4:** It singles out scikit-learn as the required skill gap and flags onsite work in Basel as a practical constraint. Leading with the forecasting pipelines is concrete advice, but the explanation could also tell the candidate how to address the scikit-learn gap.

### J15: Overqualified for a junior role; SQL missing; German is native

Posting 005, profile `java_backend`, overall 76.

> You are a good fit for this role (76). Your Java, Spring Boot, Git and Docker match; in your Software Engineer role at Isar Logistics you used Java and Docker, and you built the shipment-tracking backend there. SQL is the required skill missing. The role is in Hamburg and junior, while you prefer Munich and senior or lead roles, so if you apply, show the Isar Logistics work first.

- **Faithfulness 5:** “Good fit” is proportionate to a score of 76. The skill matches, missing SQL requirement, Isar Logistics work, and location and seniority preferences are all supported.
- **Usefulness 4:** It singles out SQL as the only missing required skill, flags two practical reasons to reconsider applying, and identifies the shipment-tracking project as the experience to lead with. The final sentence could connect that advice more directly to the employer’s logistics work rather than to the preference mismatches.

### J16: Strong fit, remote role in Germany

Posting 016, profile `java_backend`, overall 89.

> You are a strong fit for this role (89). Your Spring Boot, PostgreSQL, Kafka and Java match; at Brenner Payments you used Spring Boot and Kafka. There are no required-skill gaps, and the only mismatch is that the role is remote, while you want onsite and hybrid work. Before applying, ask whether they can offer onsite or hybrid arrangements.

- **Faithfulness 5:** The score of 89 and the absence of required skill gaps support the strong-fit verdict. The named skills, use of Spring Boot and Kafka at Brenner Payments, and remote-work mismatch are all supported.
- **Usefulness 4:** It identifies remote work as the deciding issue and gives a concrete next step. It names relevant skills but misses the chance to highlight the candidate’s card-payment migration work as a strength to emphasize.

### J17: Fit with alternatives only as nice-to-have

Posting 018, profile `java_backend`, overall 89.

> You are a strong fit for this Backend Engineer role (89). Your PostgreSQL, Docker, and REST APIs match; at Brenner Payments you used Java and Kotlin, and you led the move of the card-payment monolith to microservices on Kubernetes there. Scala, RabbitMQ, and gRPC are optional skills missing. The job is in Copenhagen, Denmark, while you prefer Munich. Your best evidence to show first is Brenner Payments.

- **Faithfulness 5:** The 89 score and full coverage of required skills support the strong-fit verdict. The optional gaps, Brenner Payments experience, and Copenhagen–Munich location difference are all supported.
- **Usefulness 4:** Leading with Brenner Payments is actionable, but the explanation doesn't explicitly flag whether hybrid work in Copenhagen is feasible as the main issue to resolve before applying.

### J18: .NET role for a Java engineer: poor fit

Posting 012, profile `java_backend`, overall 56.

> You are a moderate fit for this Senior .NET Developer role (56). Your REST APIs experience matches; at Brenner Payments you used Kubernetes and Kafka, and you led the move of the card-payment monolith to microservices on Kubernetes there. .NET is the first gap to look at, because the job title names it; Azure is missing too, because Azure Functions and Azure Kubernetes Service belong to it; C# is required and missing, and 1 more required skill is missing as well. Show the Brenner Payments work first when you apply.

- **Faithfulness 4:** The moderate verdict fits 56, and the REST API match and Brenner Payments experience are supported. The gap sentence mentions Azure Functions and Azure Kubernetes Service without explicitly saying that both are separately required and missing.
- **Usefulness 4:** It correctly puts .NET first, explains why, and tells the candidate which experience to highlight. Saying “1 more required skill” instead of naming Azure SQL Database makes the gap summary less actionable.

### J19: Principal search role: Elasticsearch missing

Posting 023, profile `java_backend`, overall 72.

> You are a good fit for this role (72). Your Java and Kafka match; at Brenner Payments you used Java and Kafka, and you led the move of the card-payment monolith to microservices on Kubernetes there. Elasticsearch is the gap to look at first, because it is a required skill and is missing. The role is in Madrid, Spain and at principal level, while you prefer Munich and onsite or hybrid work. Show Brenner Payments first when you apply.

- **Faithfulness 5:** The 72-point verdict is proportionate, and the match supports the Java and Kafka experience at Brenner Payments, the migration work, and the missing Elasticsearch requirement. The role’s location and level and the candidate’s stated preferences are reported accurately.
- **Usefulness 4:** It puts Elasticsearch first because it is required and gives the candidate concrete experience to highlight. The sentence about Madrid and principal level is less clear: onsite work matches the candidate’s preferences, while principal level is above their preferred senior or lead levels.

### J20: Machine learning role: PyTorch and LLMs missing

Posting 030, profile `data_engineer`, overall 60.

> You are a moderate fit for this role (60). Your Python matches; at Noordzee Retail you used Python and SQL, and you own the pipelines behind the sales forecasts of 300 shops there. Machine learning is the first gap to look at because the job title names it; PyTorch and LLMs are missing too, and two more required skills are missing as well. The role is senior, while you prefer mid-level. Show your work at Noordzee Retail first.

- **Faithfulness 5:** The moderate verdict fits the score of 60. The Python match, Noordzee Retail work, five missing skills, and senior role versus mid-level preference are all supported.
- **Usefulness 4:** It puts machine learning first and points to concrete experience the candidate can highlight. But it leaves FastAPI and pgvector unnamed and repeats the focus on Noordzee Retail without explaining which part of that work to emphasize.
