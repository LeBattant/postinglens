# Judge run: `explain_v2` graded by `judge_v2` on `gpt-6.2-sol`

2026-12-17 00:37 UTC · commit `8479f24`

| | |
|---|---|
| Pairs | 20 (0 without a verdict) |
| Explainer models | `gpt-5.4-mini-2026-03-17` |
| API calls | 60, 0 failed, $0.1505 |

## Grades

Final: the judge's grade, lowered to its rubric's cap where a check in code proves a violation (ADR-020). The counts are of final grades.

| Rubric | Judge mean | Final mean | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|---|
| faithfulness | 4.35 | **4.35** | 0 | 1 | 4 | 2 | 13 |
| usefulness | 3.90 | **3.90** | 0 | 0 | 4 | 14 | 2 |

## Problems found

| Problem | Judge | Checks in code | Either |
|---|---|---|---|
| `unsupported_claim` | 6 | - | 6 of 20 |
| `verdict_mismatch` | 1 | 1 | 1 of 20 |
| `no_priorities` | 2 | - | 2 of 20 |

## By pair

Grades are the judge's; an arrow shows where a check in code lowered one (ADR-020).

| Pair | Posting | Profile | Overall | Faithfulness | Usefulness | Problems |
|---|---|---|---|---|---|---|
| J01 | 001 | backend_python | 100 | 5 | 4 |  |
| J02 | 004 | backend_python | 67 | 4 | 3 | unsupported_claim, no_priorities |
| J03 | 011 | backend_python | 53 | 5 | 4 |  |
| J04 | 021 | backend_python | 94 | 5 | 4 |  |
| J05 | 014 | backend_python | 76 | 5 | 4 |  |
| J06 | 002 | frontend_junior | 89 | 5 | 4 |  |
| J07 | 022 | frontend_junior | 43 | 5 | 4 |  |
| J08 | 026 | frontend_junior | 85 | 3 | 4 | verdict_mismatch |
| J09 | 037 | frontend_junior | 57 | 3 | 3 | unsupported_claim |
| J10 | 003 | data_engineer | 86 | 5 | 5 |  |
| J11 | 011 | data_engineer | 79 | 5 | 4 |  |
| J12 | 020 | data_engineer | 67 | 3 | 3 | unsupported_claim |
| J13 | 027 | data_engineer | 78 | 4 | 3 | unsupported_claim, no_priorities |
| J14 | 033 | data_engineer | 63 | 5 | 4 |  |
| J15 | 005 | java_backend | 76 | 5 | 4 |  |
| J16 | 016 | java_backend | 89 | 5 | 5 |  |
| J17 | 018 | java_backend | 89 | 5 | 4 |  |
| J18 | 012 | java_backend | 56 | 3 | 4 | unsupported_claim |
| J19 | 023 | java_backend | 72 | 2 | 4 | unsupported_claim |
| J20 | 030 | data_engineer | 60 | 5 | 4 |  |

## Explanations and reasons

### J01: Strong fit: every required skill matches

Posting 001, profile `backend_python`, overall 100.

> You are a strong fit for this Backend Engineer (Python) role (100). Your required skills match fully, including Python, FastAPI, PostgreSQL, and GitHub Actions, and in your Senior Backend Engineer role at Ostwind Mobility you used Python and FastAPI while building and running the booking API. There are no required-skill, language, location, or work-mode gaps to flag from the match data. A good next step is to show the backend work from Ostwind Mobility first, since it lines up most closely with this role.

- **Faithfulness 5:** The strong-fit verdict is supported by the score of 100 and the absence of required gaps. The Ostwind booking API is a supported example of relevant Python and FastAPI work.
- **Usefulness 4:** The explanation gives a clear next step: lead with the Ostwind booking API. It repeats the required-skills point and misses a chance to make that example more compelling by noting that the API handled two million requests a day.

### J02: AWS matched only through its services (via)

Posting 004, profile `backend_python`, overall 67.

> You are a good fit for this Site Reliability Engineer role (67). Your AWS, AWS Lambda, Amazon S3, Terraform, and Kubernetes match, and at Ostwind Mobility you used Python and AWS Lambda while you built and ran the booking API. Amazon ECS, Amazon RDS, and three more required skills are missing too, and the role is in Dublin, Ireland while you prefer Berlin and Hamburg. Before applying, decide whether Dublin is workable for you, or whether you want to ask about the location expectation.

- **Faithfulness 4:** “Good fit” is reasonable at 67, and the skill counts and location comparison are accurate. The explanation omits that AWS matched through Amazon S3, and “while you built and ran the booking API” blurs the distinction between the API work and the separate Lambda batch-job migration.
- **Usefulness 3:** The advice to check whether Dublin is workable gives the candidate a concrete next step. But the explanation leaves Prometheus, Grafana, and Linux unnamed and does not explain which technical gaps matter most for the role.

### J03: Wrong cloud: Google Cloud services all missing

Posting 011, profile `backend_python`, overall 53.

> You are a moderate fit for this Data Platform Engineer role (53). Your Python matches, and in your Senior Backend Engineer role at Ostwind Mobility you used Python and Terraform and built and ran the booking API. Google Cloud is the first gap to look at, because Google Cloud Run, BigQuery, and Google Cloud Pub/Sub belong to it; dbt is also missing. The role is in Amsterdam, Netherlands, while you prefer Berlin or Hamburg. Before applying, decide whether you have enough Google Cloud and dbt work to lead with.

- **Faithfulness 5:** The moderate verdict fits 53, and the Python and Terraform experience, booking API work, missing skills, and location preferences are all supported.
- **Usefulness 4:** It puts Google Cloud first and explains why, identifies dbt as a separate gap, and gives concrete strengths to highlight. The closing advice is actionable but partly repeats the same two gaps.

### J04: Strong fit with a different city

Posting 021, profile `backend_python`, overall 94.

> You are a strong fit for this Backend Engineer role (94). Your Python, PostgreSQL, Docker, Git, and pytest match, and in your current role at Ostwind Mobility you used Python and PostgreSQL while building and running the booking API. The main mismatch is location: the role is in Vienna, Austria, while you prefer Berlin or Hamburg, and the role is hybrid while you prefer hybrid or remote. Before applying, decide whether you want to pursue Vienna despite that location mismatch.

- **Faithfulness 5:** The 94 score and five matched required skills support the strong-fit verdict, and the Ostwind role supports the booking API example. Vienna is outside the candidate’s preferred locations, and hybrid is correctly listed as one of their preferred work modes.
- **Usefulness 4:** It identifies Vienna as the main issue to resolve before applying and gives the candidate a concrete booking API example to highlight. The wording could make clearer that hybrid is a match, not part of the location mismatch.

### J05: Skills fit, but required Dutch is missing

Posting 014, profile `backend_python`, overall 76.

> You are a good fit for this Python Developer role (76). Your Python, Django, and PostgreSQL match, and in your Backend Developer role at Lindgren Software you used Python and Django and developed a Django platform for insurance brokers. Dutch is required and missing, and the role is onsite in Eindhoven while you prefer hybrid or remote work and Berlin or Hamburg. Before applying, decide whether you want to address the language requirement and the onsite location up front.

- **Faithfulness 5:** “Good fit” is appropriate for a score of 76. The technical matches, Django project, missing Dutch requirement, and mismatch with the candidate’s work and location preferences are all supported.
- **Usefulness 4:** It highlights the two issues to resolve before applying and gives a concrete Django project to emphasize. The advice could distinguish more clearly between confirming whether fluent Dutch is non-negotiable and deciding whether onsite work in Eindhoven is acceptable.

### J06: Junior for a senior role; only a region as location preference

Posting 002, profile `frontend_junior`, overall 89.

> You are a strong fit for this Senior Frontend Engineer role (89). Your React, TypeScript, and Next.js match, and at Studio Lumen you used React, TypeScript, and Next.js while building marketing sites and a customer portal for small businesses. The optional gaps are Vitest and GraphQL, which are nice-to-have skills that are missing. The role is senior, while you prefer junior and mid levels. Before applying, put your frontend work with React, TypeScript, and Next.js first.

- **Faithfulness 5:** The strong-fit verdict is supported by the score of 89 and the match on all required skills. The Studio Lumen work, optional gaps, and seniority preferences are all accurately described.
- **Usefulness 4:** It distinguishes optional skill gaps from the seniority mismatch and tells the candidate which work to highlight. It repeats the core tech stack and could more clearly flag seniority as the main point to weigh before applying.

### J07: Junior for a lead role

Posting 022, profile `frontend_junior`, overall 43.

> You are a limited fit for this Lead Frontend Engineer role (43). Your React and TypeScript match, and in your current Frontend Developer role you used React and TypeScript while building marketing sites and a customer portal. Redux and Storybook are required and missing, and your 2.2 years of experience is below the role’s 7+ years; the role also asks for lead seniority. Your work mode preference fits, so if you apply, lead with the Frontend Developer work and the React/TypeScript projects first.

- **Faithfulness 5:** The limited-fit verdict matches the score of 43. The profile supports the React and TypeScript project work and hybrid preference, and the explanation accurately identifies the missing required skills and the experience shortfall.
- **Usefulness 4:** It focuses on the required skills and experience gaps rather than optional tools, and tells the candidate which projects to highlight. It could be clearer about whether the jump to a lead role or the missing Redux and Storybook skills is the bigger barrier.

### J08: Junior role, but Vue.js instead of React

Posting 026, profile `frontend_junior`, overall 85.

> You are a strong fit for this Junior Web Developer role (85). Your HTML, CSS, and JavaScript match, and in your Web Development Intern role at Pixelhafen you used HTML and CSS and built landing pages and fixed layout bugs. Vue.js is the gap to look at first because the job title does not name it but it is required and missing. The role is hybrid in Ghent, while you prefer remote or hybrid work and Europe, so there is no work-mode mismatch to resolve. Before applying, show the landing-page and bug-fix work from Pixelhafen first, since that lines up directly with the role.

- **Faithfulness 3:** The skill matches, internship examples, and hybrid preference are supported. But “strong fit” overstates the verdict: the score is 85, yet Vue.js is a missing required skill.
- **Usefulness 4:** The explanation prioritizes Vue.js because it is required and gives the candidate concrete work samples to highlight. It repeats the Pixelhafen examples instead of using that space to mention another relevant strength, such as Tailwind CSS.
- **Checks in code:** `verdict_mismatch` ("strong" with missing required: Vue.js)

### J09: React Native role for a React developer

Posting 037, profile `frontend_junior`, overall 57.

> You are a moderate fit for this Senior Mobile Engineer (React Native) role (57). Your TypeScript matches, and in your Frontend Developer role at Studio Lumen you used TypeScript and built marketing sites and a customer portal. React Native is the gap to look at first because the job title names it; Swift and Kotlin are also missing required nice-to-have skills. The role is senior, while you prefer junior or mid-level work, so that is a practical mismatch to settle before applying. If you apply, lead with the TypeScript work and your frontend product-building experience.

- **Faithfulness 3:** The moderate verdict, TypeScript experience, React Native gap, and seniority preference are supported. Swift and Kotlin are missing, but the explanation incorrectly calls them required even though they are optional.
- **Usefulness 3:** It correctly puts React Native first and tells the candidate what experience to emphasize. But it gives Swift and Kotlin too much weight and leaves out the more consequential gap between 2.2 years of experience and the posting’s 5-year minimum.

### J10: Close fit with nice-to-have alternatives

Posting 003, profile `data_engineer`, overall 86.

> You are a strong fit for this Data Engineer role (86). Your SQL, Python, Apache Spark, and dbt match, and in your current Data Engineer role at Noordzee Retail you used Python and dbt while owning the pipelines behind the sales forecasts of 300 shops. The main mismatch is work mode: the role is onsite in Rotterdam, while you prefer hybrid. Before applying, decide whether you want to ask if they would consider a hybrid arrangement.

- **Faithfulness 5:** The score of 86 and the match on all four required skills support the strong-fit verdict. The Noordzee Retail example and the onsite-versus-hybrid mismatch are both supported by the data.
- **Usefulness 5:** It identifies the onsite requirement as the main deciding factor and gives the candidate a practical next step. The sales-forecast pipeline example gives them a concrete strength to highlight if they apply.

### J11: Good fit on Google Cloud

Posting 011, profile `data_engineer`, overall 79.

> You are a good fit for this role (79). Your Google Cloud, BigQuery, Python, and dbt match, and in your Data Analyst, then Data Engineer role at Polder Analytics you used Google Cloud and BigQuery while moving reporting to BigQuery and building Spark jobs for client data. Google Cloud Run and Google Cloud Pub/Sub are required and missing. The role is in Amsterdam in a hybrid setup, which matches your preferences. Before applying, show the BigQuery and Python work first, since that is the clearest overlap with the posting.

- **Faithfulness 5:** “Good fit” is reasonable at 79, and the explanation correctly names the four matched skills and two missing requirements. The Polder Analytics examples and the Amsterdam hybrid preference are supported by the profile.
- **Usefulness 4:** It highlights Cloud Run and Pub/Sub as the required gaps and gives a concrete application tip: lead with BigQuery and Python. The Polder Analytics sentence repeats BigQuery in a way that makes the example harder to read.

### J12: Azure role for a Google Cloud data engineer

Posting 020, profile `data_engineer`, overall 67.

> You are a moderate fit for this Data Engineer role (67). Your Apache Spark and SQL match, and at Polder Analytics you used Apache Spark and SQL while building Spark jobs for client data. Azure is the first gap to look at, because Azure Functions and Azure Blob Storage belong to it; Databricks and two more required skills are missing too. The role is in Brussels, Belgium, while you prefer Amsterdam, Utrecht, or Rotterdam, so before applying, decide whether to lead with the Azure-related work you can show or whether the location is a deal-breaker.

- **Faithfulness 3:** The moderate verdict, skill matches, and location comparison are supported. The profile shows Google Cloud work, not Azure-related work to lead with; it also lists SQL at Polder Analytics without tying it specifically to the Spark jobs.
- **Usefulness 3:** It rightly puts Azure first because three requirements are Azure-related and flags Brussels as a practical decision. But “two more required skills” is vague after naming Functions and Blob Storage, and the closing advice steers the candidate toward unshown Azure work rather than the Spark and SQL strengths it identifies.

### J13: Analyst role, Looker missing

Posting 027, profile `data_engineer`, overall 78.

> You are a good fit for this role (78). Your SQL and Python match, and in your last job at Noordzee Retail you used Python and SQL while owning the pipelines behind the sales forecasts of 300 shops. Looker is missing, and the role is in Oslo, Norway, while you prefer Amsterdam, Utrecht, or Rotterdam. The role is for Data Analyst, while you prefer Data Engineer, so if you apply, lead with your SQL/Python analytics work and be ready to address the location question.

- **Faithfulness 4:** The good-fit verdict is consistent with 78, and the skills, pipeline work, and preferences are supported. Calling Noordzee Retail the candidate’s “last job” is slightly imprecise because the profile lists it as ongoing.
- **Usefulness 3:** The advice to lead with SQL and Python and address the Oslo location is actionable. But the explanation lists Looker alongside preference differences without explaining that it is the only unmet required skill.

### J14: Data science role: scikit-learn missing

Posting 033, profile `data_engineer`, overall 63.

> You are a moderate fit for this Data Scientist role (63). Your Python, Pandas, and SQL match, and at Noordzee Retail you used Python and SQL, and you owned the pipelines behind the sales forecasts of 300 shops. scikit-learn is the main required gap to look at first, and Tableau and Power BI are optional missing skills. The role is onsite in Basel, Switzerland, while you prefer hybrid work and Amsterdam, Utrecht, or Rotterdam; before applying, decide whether you want to pursue the move and onsite setup.

- **Faithfulness 5:** The moderate verdict fits the score of 63. The skills, forecasting pipeline experience, and differences in work mode and location are all supported by the match data.
- **Usefulness 4:** It puts scikit-learn ahead of the optional tools and gives the candidate a concrete decision about working onsite in Basel. The forecasting example is a useful strength to highlight, though the sentence repeats Python and SQL.

### J15: Overqualified for a junior role; SQL missing; German is native

Posting 005, profile `java_backend`, overall 76.

> You are a good fit for this role (76). Your Java, Spring Boot, and Git match, and at Isar Logistics you used Java and Docker, and you built the shipment-tracking backend. SQL is the gap to look at first, because it is required and missing. The job is in Hamburg, while you prefer Munich, and the role is junior while you prefer senior and lead roles.

- **Faithfulness 5:** “Good fit” is consistent with a score of 76. The skill matches, missing SQL requirement, shipment-tracking experience, and location and seniority preferences are all supported.
- **Usefulness 4:** It puts SQL first because it is required, highlights relevant logistics experience, and flags two practical fit concerns. The strengths sentence repeats Java and could more clearly identify Docker as a bonus.

### J16: Strong fit, remote role in Germany

Posting 016, profile `java_backend`, overall 89.

> You are a strong fit for this role (89). Your Spring Boot, PostgreSQL, and Kafka match, and in your current role at Brenner Payments you used Java and Spring Boot while leading the move of the card-payment monolith to microservices on Kubernetes. The main mismatch is work mode: the role is remote, while you prefer onsite and hybrid. Before applying, decide whether you want to pursue a remote role despite that preference.

- **Faithfulness 5:** The strong-fit verdict is supported by the score of 89 and all three required skills matching. The Brenner Payments example and the difference between the remote role and the candidate’s onsite or hybrid preference are supported by the profile.
- **Usefulness 5:** It highlights the required skills and a relevant payments achievement the candidate can emphasize. It identifies the sole mismatch and turns it into a clear decision before applying.

### J17: Fit with alternatives only as nice-to-have

Posting 018, profile `java_backend`, overall 89.

> You are a strong fit for this Backend Engineer role (89). Your PostgreSQL, Docker, and REST APIs match, and in your Senior Software Engineer role at Brenner Payments you used Java and Kafka while leading the move of the card-payment monolith to microservices on Kubernetes. The main mismatch is location: the role is in Copenhagen, Denmark, while you prefer Munich. Before applying, decide whether you want to ask about the location expectation, since the rest of the match is strong.

- **Faithfulness 5:** The 89 score and complete required-skill match support the strong-fit verdict. The Brenner Payments experience and the Copenhagen–Munich mismatch are supported by the profile and posting.
- **Usefulness 4:** It makes the location mismatch the priority and gives the candidate concrete technical strengths to highlight. The last sentence repeats the strong-fit verdict and could more directly suggest asking how often the hybrid role requires being in Copenhagen.

### J18: .NET role for a Java engineer: poor fit

Posting 012, profile `java_backend`, overall 56.

> You are a moderate fit for this Senior .NET Developer role (56). Your REST APIs match, and in your current job at Brenner Payments you used Kubernetes and Microservices while leading the move of the card-payment monolith to microservices on Kubernetes. C# is the first gap to look at, because the job title names it; .NET and Azure are required and missing too. Your location, work mode, years of experience, and languages all fit, so if you apply, lead with the REST APIs work and the Kubernetes migration.

- **Faithfulness 3:** The title names .NET, not C#, though both are required and missing. The moderate verdict and the stated strengths are supported.
- **Usefulness 4:** It focuses on C#, .NET, and Azure and tells the candidate to emphasize REST API work and the Kubernetes migration. The advice is actionable, but the reason given for putting C# first is wrong.

### J19: Principal search role: Elasticsearch missing

Posting 023, profile `java_backend`, overall 72.

> You are a good fit for this Principal Engineer, Search role (72). Your Java and Kafka match, and in your current job at Brenner Payments you used Java and Kafka while leading the move of the card-payment monolith to microservices on Kubernetes. Elasticsearch is the main required-skill gap to look at first, and the role is in Madrid, Spain while you prefer Munich; the seniority is also a mismatch because the role is principal and you prefer senior or lead. Before applying, decide whether to lead with your search-relevant engineering work and whether Madrid onsite is workable.

- **Faithfulness 2:** Java and Kafka are listed for the current role, but the profile does not establish that both were used in the migration or show specific search-related work. The Elasticsearch gap and the location and seniority preference mismatches are reported correctly, and “good fit” is compatible with 72.
- **Usefulness 4:** It puts Elasticsearch first, highlights relevant strengths, and makes Madrid onsite a practical decision before applying. The advice to lead with “search-relevant engineering work” is vague because it gives no supported example.

### J20: Machine learning role: PyTorch and LLMs missing

Posting 030, profile `data_engineer`, overall 60.

> You are a moderate fit for this Senior Machine Learning Engineer role (60). Your Python matches, and in your current Data Engineer role at Noordzee Retail you used Python and owned the pipelines behind the sales forecasts of 300 shops. Machine learning is the first gap to look at, because the job title names it; PyTorch, LLMs, FastAPI, and pgvector are also required and missing. The role is senior, while your preferences are for mid-level work. Before applying, show the strongest Python-based work you have done and be ready to discuss how you would close the machine learning stack gaps.

- **Faithfulness 5:** The moderate verdict fits the score of 60. The Python match, pipeline ownership, five missing skills, and mid-level preference are all supported.
- **Usefulness 4:** It puts machine learning first and gives the candidate a concrete Python example to emphasize. The closing advice to discuss how to close the remaining gaps is vague.
